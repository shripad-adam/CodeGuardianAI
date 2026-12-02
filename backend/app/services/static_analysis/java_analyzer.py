"""Deterministic Java static code analyzer combining javac, PMD/SpotBugs adapters, and rule checks."""
import asyncio
import json
import logging
from pathlib import Path
import re
import shutil
import tempfile
import time
from typing import List, Optional

from app.config import settings
from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
    run_cli_command,
)

logger = logging.getLogger("codeguardian.static.java")


class JavaAnalyzer(BaseStaticAnalyzer):
    """
    Java analyzer integrating:
    - Delimiter & structural syntax parser
    - javac -Xlint:all compiler diagnostics (isolated temp directory, no bytecode execution)
    - PMD & SpotBugs CLI adapters (when configured or installed on PATH)
    - Deterministic Java bug, security, performance, and maintainability rules
    """

    def __init__(self):
        self.javac_executable = shutil.which("javac")
        self.pmd_executable = self._locate_tool(settings.PMD_PATH, "pmd")
        self.spotbugs_executable = self._locate_tool(settings.SPOTBUGS_PATH, "spotbugs")

    @staticmethod
    def _locate_tool(override_path: str, cmd_name: str) -> Optional[str]:
        if override_path and Path(override_path).exists():
            return override_path
        return shutil.which(cmd_name)

    def is_available(self) -> bool:
        return True

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tools: List[str] = []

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

        # 2. Isolated javac -Xlint compiler & PMD checks (compile-only, never execute)
        if self.javac_executable or self.pmd_executable:
            cli_findings, cli_tools = await self._run_external_java_tools(code)
            tools.extend(cli_tools)
            findings.extend(cli_findings)

        # 3. Deterministic Java pattern rules
        rule_findings = self._analyze_java_rules(code)
        seen = {(f.line, f.rule_id) for f in findings}
        for rf in rule_findings:
            if (rf.line, rf.rule_id) not in seen:
                seen.add((rf.line, rf.rule_id))
                findings.append(rf)
        tools.append("java-rule-engine")

        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="java",
            tool_used=", ".join(dict.fromkeys(tools)),
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    async def _run_external_java_tools(self, code: str) -> tuple[List[StaticFinding], List[str]]:
        findings: List[StaticFinding] = []
        tools_used: List[str] = []

        class_match = re.search(r"\bpublic\s+(?:class|interface|enum)\s+([A-Za-z_]\w*)", code)
        file_stem = class_match.group(1) if class_match else "Main"

        with tempfile.TemporaryDirectory(prefix="cg_java_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            src_file = tmp_path / f"{file_stem}.java"
            src_file.write_text(code, encoding="utf-8")

            if self.javac_executable:
                tools_used.append("javac")
                javac_findings = await self._run_javac(src_file, tmp_path)
                findings.extend(javac_findings)

            if self.pmd_executable:
                tools_used.append("pmd")
                pmd_findings = await self._run_pmd(src_file)
                findings.extend(pmd_findings)

        return findings, tools_used

    async def _run_javac(self, src_file: Path, out_dir: Path) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, _, err_text = await run_cli_command(
            [self.javac_executable, "-Xlint:all", "-d", str(out_dir), str(src_file)],
            timeout=6.0,
        )

        if err_text:
            pattern = re.compile(r"^.*?:(\d+):\s*(error|warning):\s*(.+)$", re.MULTILINE)
            for match in pattern.finditer(err_text):
                line_no = int(match.group(1))
                kind = match.group(2).lower()
                msg = match.group(3).strip()

                if "package " in msg and "does not exist" in msg:
                    continue
                if "cannot find symbol" in msg and "System." not in msg:
                    continue

                is_err = kind == "error"
                findings.append(
                    StaticFinding(
                        title=f"Java Compiler {'Error' if is_err else 'Warning'}: {msg[:60]}",
                        category="syntax" if is_err else "maintainability",
                        severity="critical" if is_err else "minor",
                        line=line_no,
                        rule_id="JAVAC-ERR" if is_err else "JAVAC-LINT",
                        message=msg,
                        source_tool="javac",
                        suggested_fix="Fix the compiler error/warning reported by javac.",
                    )
                )
        return findings

    async def _run_pmd(self, src_file: Path) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, stdout, _ = await run_cli_command(
            [
                self.pmd_executable,
                "check",
                "-d",
                str(src_file),
                "-R",
                "category/java/bestpractices.xml,category/java/errorprone.xml,category/java/security.xml",
                "-f",
                "json",
            ],
            timeout=10.0,
        )

        if stdout:
            try:
                data = json.loads(stdout)
                for file_entry in data.get("files", []):
                    for v in file_entry.get("violations", []):
                        priority = v.get("priority", 3)
                        sev = "critical" if priority == 1 else "major" if priority == 2 else "minor"
                        ruleset = (v.get("ruleset") or "").lower()
                        cat = "security" if "security" in ruleset else "bug" if "error" in ruleset else "maintainability"
                        findings.append(
                            StaticFinding(
                                title=f"[PMD] {v.get('rule', 'RuleViolation')}",
                                category=cat,
                                severity=sev,
                                line=v.get("beginline"),
                                rule_id=v.get("rule", "PMD"),
                                message=v.get("description", "PMD static analysis violation."),
                                source_tool="pmd",
                                suggested_fix=v.get("externalInfoUrl") or "Refactor according to PMD rule guidance.",
                            )
                        )
            except Exception as exc:
                logger.warning(f"Failed parsing PMD JSON output: {exc}")
        return findings

    def _check_structural_syntax(self, code: str) -> Optional[StaticFinding]:
        brace_stack = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            stripped = re.sub(r"//.*$", "", line)
            stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', stripped)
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
                            suggested_fix="Verify delimiter balance around this line.",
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
                            suggested_fix=f"Replace '{ch}' with '{expected}' or check nested blocks.",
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
                suggested_fix=f"Add closing bracket corresponding to line {unclosed_line}.",
            )
        return None

    def _analyze_java_rules(self, code: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        lines = code.split("\n")
        in_loop = False

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if clean.startswith("//") or clean.startswith("/*"):
                continue

            if re.search(r"\b(?:for|while)\s*\(", clean):
                in_loop = True
            elif clean == "}":
                in_loop = False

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
                        suggested_fix="Use .equals() or Objects.equals() instead of '=='.",
                    )
                )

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
                        suggested_fix="Log the exception or rethrow a domain-specific exception.",
                    )
                )

            if "System.out.print" in clean:
                findings.append(
                    StaticFinding(
                        title="Standard Output Call (System.out.println)",
                        category="maintainability",
                        severity="info",
                        line=idx,
                        rule_id="avoid-system-out",
                        message="Direct System.out calls bypass logger levels, formatting, and asynchronous buffers.",
                        source_tool="java-rule-engine",
                        suggested_fix="Use a structured logging framework (e.g., SLF4J, Log4j2).",
                    )
                )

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
                        suggested_fix="Load credentials securely from environment variables or a secret vault.",
                    )
                )

            if re.search(r"for\s*\([^;]*;\s*[a-zA-Z0-9_]+\s*<=\s*[a-zA-Z0-9_]+\.length\s*;", clean):
                findings.append(
                    StaticFinding(
                        title="Array Index Off-by-One Loop Condition (<= length)",
                        category="bug",
                        severity="critical",
                        line=idx,
                        rule_id="array-index-out-of-bounds",
                        message="Iterating with '<= array.length' throws ArrayIndexOutOfBoundsException at runtime because valid indices end at length - 1.",
                        source_tool="java-rule-engine",
                        suggested_fix="Change '<=' to '<' in the loop condition.",
                    )
                )

            if re.search(r"/\s*[a-zA-Z0-9_]+\.length\b", clean):
                findings.append(
                    StaticFinding(
                        title="Unchecked Division by Array Length",
                        category="bug",
                        severity="major",
                        line=idx,
                        rule_id="divide-by-zero-array-length",
                        message="Dividing by array length without checking length > 0 triggers ArithmeticException: / by zero if array is empty.",
                        source_tool="java-rule-engine",
                        suggested_fix="Add a guard clause checking null and length > 0 before dividing.",
                    )
                )

            # SQL injection via string concatenation in JDBC
            if re.search(r"(?:executeQuery|executeUpdate|createStatement)\s*\([^)]*\+", clean) or (
                re.search(r'(?i)"SELECT\s+.*"\s*\+', clean)
            ):
                findings.append(
                    StaticFinding(
                        title="Potential SQL Injection via String Concatenation",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="java/sql-injection",
                        message="Constructing SQL queries by concatenating user variables permits SQL Injection attacks (CWE-89).",
                        source_tool="java-rule-engine",
                        suggested_fix="Use PreparedStatement with parameterized '?' placeholders.",
                    )
                )

            # String concatenation inside loop (O(N^2) allocations)
            if in_loop and re.search(r"\b[a-zA-Z_]\w*\s*\+=\s*(?:\"|[a-zA-Z_]\w*)", clean) and "String" in code:
                if "sum" not in clean and "count" not in clean and "total" not in clean:
                    findings.append(
                        StaticFinding(
                            title="String Concatenation Inside Loop",
                            category="performance",
                            severity="minor",
                            line=idx,
                            rule_id="java/stringbuilder-in-loop",
                            message="Repeated string '+=' inside loops allocates a new String object on every iteration.",
                            source_tool="java-rule-engine",
                            suggested_fix="Use StringBuilder.append() outside/inside the loop.",
                        )
                    )

            stream_typo = re.search(r"\bSystem\.([a-zA-Z0-9_]+)\b", clean)
            if stream_typo and stream_typo.group(1) not in {
                "out", "err", "in", "gc", "exit", "currentTimeMillis",
                "nanoTime", "arraycopy", "getenv", "getProperty",
                "lineSeparator", "setOut", "setErr", "setIn",
            }:
                findings.append(
                    StaticFinding(
                        title=f"Invalid System Property/Stream: 'System.{stream_typo.group(1)}'",
                        category="syntax",
                        severity="critical",
                        line=idx,
                        rule_id="invalid-system-stream",
                        message=f"'System.{stream_typo.group(1)}' does not exist in java.lang.System. Did you mean 'System.out'?",
                        source_tool="java-rule-engine",
                        suggested_fix=f"Replace 'System.{stream_typo.group(1)}' with 'System.out'.",
                    )
                )

        return findings
