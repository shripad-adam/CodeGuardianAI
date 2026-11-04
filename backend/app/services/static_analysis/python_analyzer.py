"""Deterministic Python static analyzer using Ruff with native AST fallback."""
import ast
import json
import logging
import os
import shutil
import sys
import time
from pathlib import Path
from typing import List, Optional
import asyncio

from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
)
from app.services.static_analysis.temp_manager import temporary_source_file

logger = logging.getLogger("codeguardian.static.python")


class PythonAnalyzer(BaseStaticAnalyzer):
    """
    Python code analyzer combining Ruff (ultra-fast Rust-based linter)
    with native AST compilation checks.
    """

    def __init__(self):
        self.ruff_executable = self._locate_ruff()

    def _locate_ruff(self) -> Optional[str]:
        """Find Ruff binary in virtual environment or system PATH."""
        # Check current python environment Scripts directory (Windows)
        venv_scripts = Path(sys.prefix) / "Scripts" / "ruff.exe"
        if venv_scripts.exists():
            return str(venv_scripts)

        venv_bin = Path(sys.prefix) / "bin" / "ruff"
        if venv_bin.exists():
            return str(venv_bin)

        # Check system PATH
        return shutil.which("ruff")

    def is_available(self) -> bool:
        return self.ruff_executable is not None or True  # Always available via AST fallback

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tool_used = "ruff"

        # 1. Native AST Syntax Pre-check
        # Catches fatal syntax errors instantly with 100% precision
        syntax_finding = self._check_syntax_ast(code)
        if syntax_finding:
            findings.append(syntax_finding)
            elapsed = int((time.time() - start_time) * 1000)
            return StaticAnalysisResult(
                language="python",
                tool_used="ast-parser",
                success=True,
                findings=findings,
                execution_time_ms=elapsed,
            )

        # 2. Run Ruff if binary is present
        if self.ruff_executable:
            try:
                ruff_findings = await self._run_ruff(code)
                findings.extend(ruff_findings)
            except Exception as exc:
                logger.warning(f"Ruff execution encountered an error: {exc}. Falling back to AST analyzer.")
                tool_used = "ast-fallback"
                findings.extend(self._analyze_via_ast_visitor(code))
        else:
            tool_used = "ast-analyzer"
            findings.extend(self._analyze_via_ast_visitor(code))

        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="python",
            tool_used=tool_used,
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    def _check_syntax_ast(self, code: str) -> Optional[StaticFinding]:
        """Compile code via AST to catch syntax errors."""
        try:
            ast.parse(code)
            return None
        except SyntaxError as e:
            return StaticFinding(
                title=f"Syntax Error: {e.msg}",
                category="syntax",
                severity="critical",
                line=e.lineno,
                column=e.offset,
                rule_id="SYNTAX-001",
                message=f"Fatal syntax error at line {e.lineno}: {e.msg}",
                source_tool="python-ast",
                suggested_fix=f"Check syntax around line {e.lineno}, column {e.offset}.",
            )

    async def _run_ruff(self, code: str) -> List[StaticFinding]:
        """Execute Ruff on temporary file and parse structured JSON diagnostics."""
        findings: List[StaticFinding] = []

        async with temporary_source_file(code, extension=".py") as temp_file:
            process = await asyncio.create_subprocess_exec(
                self.ruff_executable,
                "check",
                "--output-format=json",
                "--select=E,W,F,B,S,C",  # Errors, Warnings, Pyflakes, Bugbear, Bandit, Complexity
                str(temp_file),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            try:
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=5.0)
            except asyncio.TimeoutError:
                process.kill()
                logger.error("Ruff analysis timed out after 5.0 seconds")
                return findings

            if stdout:
                try:
                    records = json.loads(stdout.decode("utf-8", errors="ignore"))
                    for record in records:
                        rule = record.get("code", "UNKNOWN")
                        cat, sev = self._categorize_ruff_rule(rule)
                        
                        fix_info = record.get("fix")
                        fix_msg = fix_info.get("message") if fix_info else None

                        findings.append(
                            StaticFinding(
                                title=f"[{rule}] {record.get('name', 'Issue')}",
                                category=cat,
                                severity=sev,
                                line=record.get("location", {}).get("row"),
                                column=record.get("location", {}).get("column"),
                                rule_id=rule,
                                message=record.get("message", ""),
                                source_tool="ruff",
                                suggested_fix=fix_msg,
                            )
                        )
                except Exception as parse_err:
                    logger.error(f"Failed to parse Ruff JSON output: {parse_err}")

        return findings

    def _categorize_ruff_rule(self, code: str) -> tuple[str, str]:
        """
        Map Ruff/Flake8/Bandit rule prefixes to category and severity.
        """
        code = code.upper()

        # Security vulnerabilities (Bandit: S...)
        if code.startswith("S"):
            return "security", "critical" if code in ["S105", "S106", "S107", "S102"] else "major"

        # Undefined variables, name errors (Pyflakes: F821, F822, F823)
        if code in ["F821", "F822", "F823"]:
            return "bug", "critical"

        # Unused imports, variables, duplicates (Pyflakes: F401, F841, etc.)
        if code.startswith("F"):
            return "maintainability", "minor"

        # Bugbear logic defects (B...)
        if code.startswith("B"):
            return "bug", "major"

        # PEP8 Style & Formatting (E..., W...)
        if code.startswith("E") or code.startswith("W"):
            return "style", "info"

        # Complexity issues (C...)
        if code.startswith("C"):
            return "maintainability", "major"

        return "maintainability", "minor"

    def _analyze_via_ast_visitor(self, code: str) -> List[StaticFinding]:
        """
        Pure Python AST visitor detecting code smells and security anti-patterns
        when external CLI tools are unavailable.
        """
        findings = []
        try:
            tree = ast.parse(code)
        except Exception:
            return findings

        for node in ast.walk(tree):
            # 1. Bare except clauses (except:)
            if isinstance(node, ast.ExceptHandler) and node.type is None:
                findings.append(
                    StaticFinding(
                        title="Bare Exception Handler",
                        category="bug",
                        severity="major",
                        line=node.lineno,
                        rule_id="AST-B001",
                        message="Bare 'except:' catches system-exiting exceptions like KeyboardInterrupt and SystemExit.",
                        source_tool="python-ast",
                        suggested_fix="Specify exact exception class, e.g. 'except Exception:' or 'except ValueError:'."
                    )
                )

            # 2. Dangerous function calls (eval, exec)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in ("eval", "exec"):
                    findings.append(
                        StaticFinding(
                            title=f"Dangerous Function Call: {node.func.id}()",
                            category="security",
                            severity="critical",
                            line=node.lineno,
                            rule_id="AST-S102",
                            message=f"Use of {node.func.id}() allows arbitrary code execution and injection vulnerabilities.",
                            source_tool="python-ast",
                            suggested_fix="Refactor using ast.literal_eval() or safe parsing logic."
                        )
                    )

            # 3. Mutable default arguments (def foo(x=[]))
            if isinstance(node, ast.FunctionDef):
                for default in node.args.defaults:
                    if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                        findings.append(
                            StaticFinding(
                                title="Mutable Default Argument",
                                category="bug",
                                severity="major",
                                line=node.lineno,
                                rule_id="AST-B006",
                                message="Default arguments are evaluated once at function definition time, persisting mutations across calls.",
                                source_tool="python-ast",
                                suggested_fix="Use 'None' as the default value and initialize the collection inside the function."
                            )
                        )

        return findings
