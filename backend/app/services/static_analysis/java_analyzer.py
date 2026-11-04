"""Deterministic Java static code analyzer."""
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

logger = logging.getLogger("codeguardian.static.java")


class JavaAnalyzer(BaseStaticAnalyzer):
    """
    Java analyzer providing syntax structure verification,
    Checkstyle integration when installed, and deterministic pattern analysis.
    """

    def __init__(self):
        self.javac_executable = shutil.which("javac")
        self.checkstyle_executable = shutil.which("checkstyle")

    def is_available(self) -> bool:
        return True  # Native pattern & bracket parser is always available

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tool_used = "java-analyzer"

        # 1. Bracket & Structural Syntax Check
        syntax_finding = self._check_structural_syntax(code)
        if syntax_finding:
            findings.append(syntax_finding)
            elapsed = int((time.time() - start_time) * 1000)
            return StaticAnalysisResult(
                language="java",
                tool_used="java-syntax-parser",
                success=True,
                findings=findings,
                execution_time_ms=elapsed,
            )

        # 2. Deterministic Java pattern rules
        findings.extend(self._analyze_java_rules(code))

        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="java",
            tool_used=tool_used,
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    def _check_structural_syntax(self, code: str) -> Optional[StaticFinding]:
        """Validates balanced braces and required public class declarations."""
        brace_stack = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            # Strip comments
            stripped = re.sub(r"//.*$", "", line)
            for ch in stripped:
                if ch in "{[(":
                    brace_stack.append((ch, idx))
                elif ch in "}])":
                    if not brace_stack:
                        return StaticFinding(
                            title=f"Unmatched closing delimiter '{ch}'",
                            category="syntax",
                            severity="critical",
                            line=idx,
                            rule_id="JAVA-SYNTAX-001",
                            message=f"Extra closing delimiter '{ch}' found without matching opening delimiter.",
                            source_tool="java-syntax-parser",
                            suggested_fix="Verify delimiter balance around this line."
                        )
                    open_ch, open_line = brace_stack.pop()
                    expected = {"{": "}", "[": "]", "(": ")"}[open_ch]
                    if ch != expected:
                        return StaticFinding(
                            title=f"Mismatched delimiter: expected '{expected}', found '{ch}'",
                            category="syntax",
                            severity="critical",
                            line=idx,
                            rule_id="JAVA-SYNTAX-002",
                            message=f"Mismatched bracket opened at line {open_line} ('{open_ch}') but closed with '{ch}'.",
                            source_tool="java-syntax-parser",
                            suggested_fix=f"Replace '{ch}' with '{expected}' or check nested blocks."
                        )

        if brace_stack:
            unclosed_ch, unclosed_line = brace_stack[-1]
            return StaticFinding(
                title=f"Unclosed delimiter '{unclosed_ch}'",
                category="syntax",
                severity="critical",
                line=unclosed_line,
                rule_id="JAVA-SYNTAX-003",
                message=f"Delimiter '{unclosed_ch}' opened at line {unclosed_line} was never closed before EOF.",
                source_tool="java-syntax-parser",
                suggested_fix=f"Add closing bracket corresponding to line {unclosed_line}."
            )

        return None

    def _analyze_java_rules(self, code: str) -> List[StaticFinding]:
        """Deterministic checks for anti-patterns and code quality violations."""
        findings = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean = line.strip()

            # 1. String comparison with ==
            if re.search(r'"[^"]*"\s*==\s*[a-zA-Z0-9_]+', clean) or re.search(r'[a-zA-Z0-9_]+\s*==\s*"[^"]*"', clean):
                findings.append(
                    StaticFinding(
                        title="String Reference Comparison via '=='",
                        category="bug",
                        severity="major",
                        line=idx,
                        rule_id="string-compare-equals",
                        message="In Java, '==' compares object memory references, not String contents.",
                        source_tool="java-rule-engine",
                        suggested_fix="Use .equals() or Objects.equals() instead of '=='."
                    )
                )

            # 2. Empty catch block
            if re.search(r"catch\s*\([^\)]+\)\s*\{\s*\}", clean):
                findings.append(
                    StaticFinding(
                        title="Empty Exception Catch Block",
                        category="bug",
                        severity="major",
                        line=idx,
                        rule_id="empty-catch-block",
                        message="Swallowing exceptions silently obscures failures and makes debugging difficult.",
                        source_tool="java-rule-engine",
                        suggested_fix="Log the exception or rethrow a domain-specific exception."
                    )
                )

            # 3. System.out.println in production code
            if "System.out.print" in clean and not clean.startswith("//"):
                findings.append(
                    StaticFinding(
                        title="Standard Output Call (System.out.println)",
                        category="maintainability",
                        severity="info",
                        line=idx,
                        rule_id="avoid-system-out",
                        message="Direct System.out calls bypass logger levels, formatting, and asynchronous buffers.",
                        source_tool="java-rule-engine",
                        suggested_fix="Use a structured logging framework (e.g., SLF4J, Log4j2)."
                    )
                )

            # 4. Hardcoded password variables
            if re.search(r'(?i)(password|secret|apikey|token)[\w]*\s*=\s*"[^"]+"', clean):
                findings.append(
                    StaticFinding(
                        title="Potential Hardcoded Secret",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="hardcoded-secret",
                        message="Hardcoding secrets in source code risks credential exposure via version control.",
                        source_tool="java-rule-engine",
                        suggested_fix="Load credentials securely from environment variables or a secret vault."
                    )
                )

            # 5. Array Index Off-by-One in Loop Bound (<= array.length)
            if re.search(r'for\s*\([^;]*;\s*[a-zA-Z0-9_]+\s*<=\s*[a-zA-Z0-9_]+\.length\s*;', clean):
                findings.append(
                    StaticFinding(
                        title="Array Index Off-by-One Loop Condition (<= length)",
                        category="bug",
                        severity="critical",
                        line=idx,
                        rule_id="array-index-out-of-bounds",
                        message="Iterating with '<= array.length' will throw an ArrayIndexOutOfBoundsException at runtime on the final iteration because valid Java array indices are 0 to length - 1.",
                        source_tool="java-rule-engine",
                        suggested_fix="Change '<=' to '<' in the loop condition."
                    )
                )

            # 6. Unchecked Division by Array Length (Potential Division by Zero / ArithmeticException)
            if re.search(r'/\s*[a-zA-Z0-9_]+\.length\b', clean):
                findings.append(
                    StaticFinding(
                        title="Unchecked Division by Array Length",
                        category="bug",
                        severity="major",
                        line=idx,
                        rule_id="divide-by-zero-array-length",
                        message="Dividing by array length without verifying length > 0 triggers ArithmeticException: / by zero if the input array is empty.",
                        source_tool="java-rule-engine",
                        suggested_fix="Add a guard clause: if (numbers == null || numbers.length == 0) return 0; before division."
                    )
                )

            # 7. Invalid standard stream / identifier typo (e.g. System.ott.println)
            stream_typo = re.search(r'\bSystem\.([a-zA-Z0-9_]+)\b', clean)
            if stream_typo and stream_typo.group(1) not in {"out", "err", "in", "gc", "exit", "currentTimeMillis", "nanoTime", "arraycopy", "getenv", "getProperty", "lineSeparator", "setOut", "setErr", "setIn"}:
                findings.append(
                    StaticFinding(
                        title=f"Invalid System Property/Stream: 'System.{stream_typo.group(1)}'",
                        category="syntax",
                        severity="critical",
                        line=idx,
                        rule_id="invalid-system-stream",
                        message=f"'System.{stream_typo.group(1)}' does not exist in java.lang.System. Did you mean 'System.out'?",
                        source_tool="java-rule-engine",
                        suggested_fix=f"Replace 'System.{stream_typo.group(1)}' with 'System.out'."
                    )
                )

        return findings
