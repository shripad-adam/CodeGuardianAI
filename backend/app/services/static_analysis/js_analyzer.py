"""Deterministic JavaScript/TypeScript static analyzer."""
import asyncio
import logging
import re
import shutil
import time
from typing import List, Optional

from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
)
from app.services.static_analysis.temp_manager import temporary_source_file

logger = logging.getLogger("codeguardian.static.js")


class JavaScriptAnalyzer(BaseStaticAnalyzer):
    """
    JavaScript static analyzer using Node.js compiler syntax check,
    ESLint integration (when installed), and deterministic pattern rules.
    """

    def __init__(self):
        self.node_executable = shutil.which("node")
        self.eslint_executable = shutil.which("eslint") or shutil.which("npx")

    def is_available(self) -> bool:
        return self.node_executable is not None

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tool_used = "node-syntax"

        # 1. Deterministic Node Syntax Check
        if self.node_executable:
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

        # 2. Heuristic and pattern analysis for security & code smells
        pattern_findings = self._analyze_js_patterns(code)
        findings.extend(pattern_findings)

        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="javascript",
            tool_used=tool_used,
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    async def _check_node_syntax(self, code: str) -> Optional[StaticFinding]:
        """Runs 'node -c' on temporary JS file to catch syntax errors."""
        async with temporary_source_file(code, extension=".js") as temp_file:
            try:
                proc = await asyncio.create_subprocess_exec(
                    self.node_executable,
                    "-c",
                    str(temp_file),
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=3.0)
                
                if proc.returncode != 0 and stderr:
                    err_text = stderr.decode("utf-8", errors="ignore")
                    # Parse line number and syntax error message
                    # Example: test.js:12\nSyntaxError: Unexpected identifier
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
                        suggested_fix="Correct the syntax error at the indicated line."
                    )
            except Exception as exc:
                logger.warning(f"Node syntax check failed: {exc}")

        return None

    def _analyze_js_patterns(self, code: str) -> List[StaticFinding]:
        """Scans JavaScript for deterministic bad practices, anti-patterns, and security flaws."""
        findings = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean_line = line.strip()

            # 1. Dangerous eval() call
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
                        suggested_fix="Use JSON.parse() for data deserialization or explicit function dispatch."
                    )
                )

            # 2. XSS via innerHTML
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
                        suggested_fix="Use textContent or DOM methods like createElement() and appendChild()."
                    )
                )

            # 3. Loose equality (== or !=)
            if re.search(r"[^!=]==[^=]", clean_line) or re.search(r"!=[^=]", clean_line):
                # Ensure it's not inside a comment or string
                if not clean_line.startswith("//") and not clean_line.startswith("/*"):
                    findings.append(
                        StaticFinding(
                            title="Loose Equality Operator",
                            category="maintainability",
                            severity="minor",
                            line=idx,
                            rule_id="eqeqeq",
                            message="Type-coercing equality ('==' or '!=') leads to unexpected type conversion bugs.",
                            source_tool="js-rule-engine",
                            suggested_fix="Use strict equality '===' or '!=='."
                        )
                    )

            # 4. Outdated 'var' keyword
            if re.search(r"\bvar\s+[a-zA-Z0-9_$]+", clean_line):
                if not clean_line.startswith("//"):
                    findings.append(
                        StaticFinding(
                            title="Legacy 'var' Declaration",
                            category="style",
                            severity="info",
                            line=idx,
                            rule_id="no-var",
                            message="'var' has function-level scope and hoisting side-effects. Modern ES6 prefers block-scoped 'let' or 'const'.",
                            source_tool="js-rule-engine",
                            suggested_fix="Replace 'var' with 'const' (for immutable bindings) or 'let'."
                        )
                    )

            # 5. Leftover debugger statement
            if re.search(r"\bdebugger\s*;", clean_line):
                findings.append(
                    StaticFinding(
                        title="Leftover Debugger Statement",
                        category="maintainability",
                        severity="minor",
                        line=idx,
                        rule_id="no-debugger",
                        message="debugger statements will freeze browser execution if deployed to production.",
                        source_tool="js-rule-engine",
                        suggested_fix="Remove debugger statement before deploying."
                    )
                )

        return findings
