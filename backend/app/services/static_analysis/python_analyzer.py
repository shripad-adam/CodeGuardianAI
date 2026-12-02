"""Deterministic Python static analyzer combining AST, Ruff, Bandit, and Pylint."""
import ast
import asyncio
import json
import logging
import shutil
import sys
import time
from pathlib import Path
from typing import List, Optional

from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
    run_cli_command,
)
from app.services.static_analysis.temp_manager import temporary_source_file

logger = logging.getLogger("codeguardian.static.python")


class PythonAnalyzer(BaseStaticAnalyzer):
    """
    Python code analyzer combining:
    - Native AST syntax & security checks
    - Ruff (lint, bugbear, complexity)
    - Bandit (security vulnerability scanner)
    - Pylint (deep logical/error/maintainability checks)
    """

    def __init__(self):
        self.ruff_executable = self._locate_venv_or_path("ruff")
        self.bandit_executable = self._locate_venv_or_path("bandit")
        self.pylint_executable = self._locate_venv_or_path("pylint")

    def _locate_venv_or_path(self, tool_name: str) -> Optional[str]:
        venv_scripts = Path(sys.prefix) / "Scripts" / f"{tool_name}.exe"
        if venv_scripts.exists():
            return str(venv_scripts)

        venv_bin = Path(sys.prefix) / "bin" / tool_name
        if venv_bin.exists():
            return str(venv_bin)

        return shutil.which(tool_name)

    def is_available(self) -> bool:
        return True  # AST fallback is always available

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tools_used: List[str] = []

        # 1. Native AST Syntax Pre-check
        syntax_finding = self._check_syntax_ast(code)
        if syntax_finding:
            findings.append(syntax_finding)
            elapsed = int((time.time() - start_time) * 1000)
            return StaticAnalysisResult(
                language="python",
                tool_used="python-ast",
                success=True,
                findings=findings,
                execution_time_ms=elapsed,
            )

        # Write temp file once and run Ruff, Bandit, and Pylint concurrently
        async with temporary_source_file(code, extension=".py") as temp_file:
            tasks = []
            if self.ruff_executable:
                tools_used.append("ruff")
                tasks.append(self._run_ruff(str(temp_file)))
            if self.bandit_executable:
                tools_used.append("bandit")
                tasks.append(self._run_bandit(str(temp_file)))
            if self.pylint_executable:
                tools_used.append("pylint")
                tasks.append(self._run_pylint(str(temp_file)))

            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for res in results:
                    if isinstance(res, list):
                        findings.extend(res)
                    elif isinstance(res, Exception):
                        logger.warning(f"Python linter task warning: {res}")

        # Supplement with AST visitor checks if no external tools ran or to catch extra patterns
        if not tools_used:
            tools_used.append("python-ast")
        ast_findings = self._analyze_via_ast_visitor(code)
        self._merge_unique(findings, ast_findings)

        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="python",
            tool_used=", ".join(tools_used),
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    def _merge_unique(self, target: List[StaticFinding], additions: List[StaticFinding]) -> None:
        seen = {(f.line, f.category, f.title.lower()[:24]) for f in target}
        for item in additions:
            # Avoid duplicating same-line eval/exec/bare-except already flagged by Ruff/Bandit
            if any(
                existing.line == item.line and existing.category == item.category
                and (
                    ("eval" in existing.title.lower() and "eval" in item.title.lower())
                    or ("exec" in existing.title.lower() and "exec" in item.title.lower())
                    or ("except" in existing.title.lower() and "except" in item.title.lower())
                    or ("mutable" in existing.title.lower() and "mutable" in item.title.lower())
                )
                for existing in target
            ):
                continue
            key = (item.line, item.category, item.title.lower()[:24])
            if key not in seen:
                seen.add(key)
                target.append(item)

    def _check_syntax_ast(self, code: str) -> Optional[StaticFinding]:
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

    async def _run_ruff(self, file_path: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, stdout, _ = await run_cli_command(
            [
                self.ruff_executable,
                "check",
                "--output-format=json",
                "--select=E,W,F,B,S,C,SIM",
                file_path,
            ],
            timeout=6.0,
        )

        if stdout:
            try:
                records = json.loads(stdout)
                for record in records:
                    rule = record.get("code", "UNKNOWN")
                    cat, sev = self._categorize_ruff_rule(rule)
                    fix_info = record.get("fix")
                    fix_msg = fix_info.get("message") if isinstance(fix_info, dict) else None
                    findings.append(
                        StaticFinding(
                            title=f"[{rule}] {record.get('name', 'Lint Issue')}",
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
            except Exception as exc:
                logger.warning(f"Failed parsing Ruff JSON: {exc}")
        return findings

    async def _run_bandit(self, file_path: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, stdout, _ = await run_cli_command(
            [self.bandit_executable, "-f", "json", "-q", file_path],
            timeout=8.0,
        )

        if stdout:
            try:
                data = json.loads(stdout)
                for issue in data.get("results", []):
                    raw_sev = (issue.get("issue_severity") or "MEDIUM").upper()
                    sev = "critical" if raw_sev == "HIGH" else "major" if raw_sev == "MEDIUM" else "minor"
                    test_id = issue.get("test_id", "B000")
                    findings.append(
                        StaticFinding(
                            title=f"[{test_id}] {issue.get('test_name', 'Security Risk').replace('_', ' ').title()}",
                            category="security",
                            severity=sev,
                            line=issue.get("line_number"),
                            rule_id=test_id,
                            message=issue.get("issue_text", "Security issue detected by Bandit."),
                            source_tool="bandit",
                            suggested_fix=issue.get("more_info") or "Replace insecure construct with a hardened alternative.",
                        )
                    )
            except Exception as exc:
                logger.warning(f"Failed parsing Bandit JSON: {exc}")
        return findings

    async def _run_pylint(self, file_path: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, stdout, _ = await run_cli_command(
            [
                self.pylint_executable,
                "--output-format=json",
                "--disable=C0114,C0115,C0116,C0103,R0903",
                "--score=n",
                file_path,
            ],
            timeout=8.0,
        )

        if stdout:
            try:
                records = json.loads(stdout)
                for rec in records:
                    msg_type = (rec.get("type") or "warning").lower()
                    msg_id = rec.get("message-id", "W0000")
                    if msg_type in ("fatal", "error"):
                        cat, sev = "bug", "critical"
                    elif msg_type == "warning":
                        cat, sev = "bug", "major"
                    elif msg_type == "refactor":
                        cat, sev = "maintainability", "minor"
                    else:
                        cat, sev = "style", "info"

                    findings.append(
                        StaticFinding(
                            title=f"[{msg_id}] {rec.get('symbol', 'pylint-issue')}",
                            category=cat,
                            severity=sev,
                            line=rec.get("line"),
                            column=rec.get("column"),
                            rule_id=msg_id,
                            message=rec.get("message", ""),
                            source_tool="pylint",
                            suggested_fix="Refactor the flagged statement according to Pylint diagnostics.",
                        )
                    )
            except Exception as exc:
                logger.warning(f"Failed parsing Pylint JSON: {exc}")
        return findings

    def _categorize_ruff_rule(self, code: str) -> tuple[str, str]:
        code = code.upper()
        if code.startswith("S"):
            return "security", "critical" if code in ["S105", "S106", "S107", "S102", "S602", "S608"] else "major"
        if code in ["F821", "F822", "F823"]:
            return "bug", "critical"
        if code.startswith("F"):
            return "maintainability", "minor"
        if code.startswith("B"):
            return "bug", "major"
        if code.startswith("E") or code.startswith("W"):
            return "style", "info"
        if code.startswith("C"):
            return "maintainability", "major"
        if code.startswith("SIM"):
            return "maintainability", "minor"
        return "maintainability", "minor"

    def _analyze_via_ast_visitor(self, code: str) -> List[StaticFinding]:
        findings = []
        try:
            tree = ast.parse(code)
        except Exception:
            return findings

        for node in ast.walk(tree):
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
                        suggested_fix="Specify exact exception class, e.g. 'except Exception:' or 'except ValueError:'.",
                    )
                )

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
                            suggested_fix="Refactor using ast.literal_eval() or safe parsing logic.",
                        )
                    )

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
                                suggested_fix="Use 'None' as the default value and initialize the collection inside the function.",
                            )
                        )
        return findings
