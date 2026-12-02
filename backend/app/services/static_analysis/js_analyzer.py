"""Deterministic JavaScript/TypeScript static analyzer with ESLint & Node.js integration."""
import asyncio
import json
import logging
from pathlib import Path
import re
import shutil
import time
from typing import List, Optional

from app.config import BACKEND_DIR, settings
from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
    run_cli_command,
)
from app.services.static_analysis.temp_manager import temporary_source_file

logger = logging.getLogger("codeguardian.static.js")


class ESLintRunnerMixin:
    """Shared ESLint execution and JSON parsing helper for JS, React, Node.js, and MERN analyzers."""

    def _locate_eslint(self) -> Optional[str]:
        if settings.ESLINT_PATH and Path(settings.ESLINT_PATH).exists():
            return settings.ESLINT_PATH
        local_win = BACKEND_DIR / "tools" / "eslint" / "node_modules" / ".bin" / "eslint.cmd"
        if local_win.exists():
            return str(local_win)
        local_unix = BACKEND_DIR / "tools" / "eslint" / "node_modules" / ".bin" / "eslint"
        if local_unix.exists():
            return str(local_unix)
        return shutil.which("eslint")

    def _get_eslint_config(self, react_mode: bool = False) -> Optional[str]:
        cfg_name = "eslintrc.react.json" if react_mode else "eslintrc.js.json"
        cfg_path = BACKEND_DIR / "tools" / "eslint" / cfg_name
        return str(cfg_path) if cfg_path.exists() else None

    async def _run_eslint(
        self,
        code: str,
        extension: str = ".js",
        react_mode: bool = False,
    ) -> List[StaticFinding]:
        eslint_bin = self._locate_eslint()
        cfg_path = self._get_eslint_config(react_mode=react_mode)
        if not eslint_bin or not cfg_path:
            return []

        findings: List[StaticFinding] = []
        async with temporary_source_file(code, extension=extension) as temp_file:
            _, stdout, _ = await run_cli_command(
                [
                    eslint_bin,
                    "--no-eslintrc",
                    "-c",
                    cfg_path,
                    "--format",
                    "json",
                    str(temp_file),
                ],
                timeout=8.0,
            )

            if stdout:
                try:
                    results = json.loads(stdout)
                    for file_res in results:
                        for msg in file_res.get("messages", []):
                            rule_id = msg.get("ruleId") or "eslint-syntax"
                            fatal = msg.get("fatal", False)
                            eslint_sev = msg.get("severity", 1)

                            if fatal or rule_id == "eslint-syntax":
                                cat, sev = "syntax", "critical"
                            elif any(k in rule_id for k in ("eval", "danger", "xss", "implied")):
                                cat, sev = "security", "critical"
                            elif any(k in rule_id for k in ("hooks", "key", "mutation", "unreachable", "constant-condition")):
                                cat, sev = "bug", "major" if eslint_sev == 2 else "minor"
                            elif rule_id in ("eqeqeq", "no-unused-vars"):
                                cat, sev = "maintainability", "minor"
                            else:
                                cat, sev = "style", "info" if eslint_sev == 1 else "minor"

                            findings.append(
                                StaticFinding(
                                    title=f"[{rule_id}] {msg.get('message', 'ESLint diagnostic')[:72]}",
                                    category=cat,
                                    severity=sev,
                                    line=msg.get("line"),
                                    column=msg.get("column"),
                                    rule_id=rule_id,
                                    message=msg.get("message", ""),
                                    source_tool="eslint",
                                    suggested_fix=f"Resolve ESLint rule '{rule_id}' violation.",
                                )
                            )
                except Exception as exc:
                    logger.warning(f"Failed parsing ESLint JSON output: {exc}")
        return findings


class JavaScriptAnalyzer(ESLintRunnerMixin, BaseStaticAnalyzer):
    """
    JavaScript static analyzer combining Node.js syntax check,
    ESLint diagnostics, and deterministic security/quality pattern rules.
    """

    def __init__(self):
        self.node_executable = shutil.which("node")

    def is_available(self) -> bool:
        return True

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tools: List[str] = []

        # 1. Node Syntax Check
        if self.node_executable:
            tools.append("node-compiler")
            syntax_finding = await self._check_node_syntax(code)
            if syntax_finding:
                findings.append(syntax_finding)
                elapsed = int((time.time() - start_time) * 1000)
                return StaticAnalysisResult(
                    language="javascript",
                    tool_used="node-compiler",
                    success=True,
                    findings=findings,
                    execution_time_ms=elapsed,
                )

        # 2. Real ESLint execution
        eslint_findings = await self._run_eslint(code, extension=".js", react_mode=False)
        if self._locate_eslint():
            tools.append("eslint")
        findings.extend(eslint_findings)

        # 3. Deterministic JS pattern rules (deduplicated against ESLint)
        pattern_findings = self._analyze_js_patterns(code)
        self._dedup_append(findings, pattern_findings)

        if not tools:
            tools.append("js-rule-engine")
        else:
            tools.append("js-rule-engine")

        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="javascript",
            tool_used=", ".join(tools),
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    def _dedup_append(self, target: List[StaticFinding], additions: List[StaticFinding]) -> None:
        existing_pairs = {(f.line, f.rule_id) for f in target}
        for item in additions:
            if (item.line, item.rule_id) not in existing_pairs:
                existing_pairs.add((item.line, item.rule_id))
                target.append(item)

    async def _check_node_syntax(self, code: str) -> Optional[StaticFinding]:
        # Skip node -c for ES module import/export if file uses ESM syntax without package.json module flag;
        # ESLint handles ESM syntax reliably, while node -c catches CJS syntax fast.
        if re.search(r"^\s*(?:import|export)\s+", code, re.MULTILINE):
            return None

        async with temporary_source_file(code, extension=".js") as temp_file:
            returncode, _, err_text = await run_cli_command(
                [self.node_executable, "-c", str(temp_file)],
                timeout=3.0,
            )
            if returncode not in (0, -1) and err_text:
                line_match = re.search(r":(\d+)\r?\n", err_text)
                line_no = int(line_match.group(1)) if line_match else None
                msg_match = re.search(r"SyntaxError:\s*(.*)", err_text)
                err_msg = msg_match.group(1).strip() if msg_match else "Syntax error detected"

                return StaticFinding(
                    title=f"JavaScript Syntax Error: {err_msg}",
                    category="syntax",
                    severity="critical",
                    line=line_no,
                    rule_id="JS-SYNTAX-001",
                    message=err_msg,
                    source_tool="node-compiler",
                    suggested_fix="Correct the syntax error at the indicated line.",
                )
        return None

    def _analyze_js_patterns(self, code: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean_line = line.strip()
            if clean_line.startswith("//") or clean_line.startswith("/*"):
                continue

            if re.search(r"\beval\s*\(", clean_line):
                findings.append(
                    StaticFinding(
                        title="Dangerous eval() Execution",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="no-eval",
                        message="eval() executes arbitrary strings as code, presenting catastrophic XSS and injection vulnerabilities.",
                        source_tool="js-rule-engine",
                        suggested_fix="Use JSON.parse() for data deserialization or explicit function dispatch.",
                    )
                )

            if re.search(r"\.innerHTML\s*=", clean_line):
                findings.append(
                    StaticFinding(
                        title="Potential XSS via innerHTML",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="no-inner-html",
                        message="Assigning unescaped user input to innerHTML exposes the application to Cross-Site Scripting (XSS).",
                        source_tool="js-rule-engine",
                        suggested_fix="Use textContent or DOM methods like createElement() and appendChild().",
                    )
                )

            if re.search(r"[^!=]==[^=]", clean_line) or re.search(r"!=[^=]", clean_line):
                findings.append(
                    StaticFinding(
                        title="Loose Equality Operator",
                        category="maintainability",
                        severity="minor",
                        line=idx,
                        rule_id="eqeqeq",
                        message="Type-coercing equality ('==' or '!=') leads to unexpected type conversion bugs.",
                        source_tool="js-rule-engine",
                        suggested_fix="Use strict equality '===' or '!=='.",
                    )
                )

            if re.search(r"\bvar\s+[a-zA-Z0-9_$]+", clean_line):
                findings.append(
                    StaticFinding(
                        title="Legacy 'var' Declaration",
                        category="style",
                        severity="info",
                        line=idx,
                        rule_id="no-var",
                        message="'var' has function-level scope and hoisting side-effects. Modern ES6 prefers 'let' or 'const'.",
                        source_tool="js-rule-engine",
                        suggested_fix="Replace 'var' with 'const' or 'let'.",
                    )
                )

            if re.search(r"\bdebugger\s*;", clean_line):
                findings.append(
                    StaticFinding(
                        title="Leftover Debugger Statement",
                        category="maintainability",
                        severity="minor",
                        line=idx,
                        rule_id="no-debugger",
                        message="debugger statements will pause browser execution if deployed to production.",
                        source_tool="js-rule-engine",
                        suggested_fix="Remove debugger statement before deploying.",
                    )
                )

            if re.search(r'(?i)(password|secret|apikey|api_key|token)\s*[:=]\s*["\'][^"\']{6,}["\']', clean_line):
                findings.append(
                    StaticFinding(
                        title="Hardcoded Credential or API Secret",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="no-hardcoded-secret",
                        message="Hardcoding credentials in JavaScript bundles or scripts risks credential compromise.",
                        source_tool="js-rule-engine",
                        suggested_fix="Move secrets into environment variables or secure backend configuration.",
                    )
                )

        return findings
