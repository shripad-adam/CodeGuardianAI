"""Deterministic C static code analyzer using GCC compiler checks, Cppcheck/Clang-Tidy adapters, and C memory rules."""
import asyncio
import logging
from pathlib import Path
import re
import shutil
import time
import xml.etree.ElementTree as ET
from typing import List, Optional

from app.config import settings
from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
    run_cli_command,
)
from app.services.static_analysis.temp_manager import temporary_source_file

logger = logging.getLogger("codeguardian.static.c")


class CBaseMixin:
    """Shared delimiter, compiler (-fsyntax-only), Cppcheck, and Clang-Tidy utilities for C and C++."""

    @staticmethod
    def _locate_tool(override_path: str, cmd_name: str) -> Optional[str]:
        if override_path and Path(override_path).exists():
            return override_path
        return shutil.which(cmd_name)

    def _check_delimiters(self, code: str, prefix: str = "C") -> Optional[StaticFinding]:
        stack = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean = re.sub(r"//.*$", "", line)
            clean = re.sub(r'"(?:\\.|[^"\\])*"', '""', clean)
            for ch in clean:
                if ch in "{[(":
                    stack.append((ch, idx))
                elif ch in "}])":
                    if not stack:
                        return StaticFinding(
                            title=f"Unmatched Closing Delimiter '{ch}'",
                            category="syntax",
                            severity="critical",
                            line=idx,
                            rule_id=f"{prefix}-SYNTAX-001",
                            message=f"Extra closing delimiter '{ch}' found without opening counterpart.",
                            source_tool=f"{prefix.lower()}-syntax-parser",
                            suggested_fix="Verify delimiter balance around this line.",
                        )
                    open_ch, open_line = stack.pop()
                    expected = {"{": "}", "[": "]", "(": ")"}[open_ch]
                    if ch != expected:
                        return StaticFinding(
                            title=f"Mismatched Delimiter: Expected '{expected}', Found '{ch}'",
                            category="syntax",
                            severity="critical",
                            line=idx,
                            rule_id=f"{prefix}-SYNTAX-002",
                            message=f"Block opened at line {open_line} with '{open_ch}' was closed with '{ch}'.",
                            source_tool=f"{prefix.lower()}-syntax-parser",
                            suggested_fix=f"Replace '{ch}' with '{expected}'.",
                        )

        if stack:
            open_ch, open_line = stack[-1]
            return StaticFinding(
                title=f"Unclosed Delimiter '{open_ch}'",
                category="syntax",
                severity="critical",
                line=open_line,
                rule_id=f"{prefix}-SYNTAX-003",
                message=f"Delimiter '{open_ch}' opened at line {open_line} is never closed.",
                source_tool=f"{prefix.lower()}-syntax-parser",
                suggested_fix="Add corresponding closing delimiter before end of file.",
            )
        return None

    async def _run_compiler_syntax(
        self,
        compiler_exe: str,
        file_path: str,
        extra_flags: List[str],
        tool_label: str,
    ) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, _, err_text = await run_cli_command(
            [compiler_exe, "-fsyntax-only", "-Wall", "-Wextra", *extra_flags, file_path],
            timeout=6.0,
        )

        if err_text:
            pattern = re.compile(r":(\d+):(?:\d+:)?\s*(fatal error|error|warning):\s*(.+)$", re.MULTILINE)
            for m in pattern.finditer(err_text):
                line_no = int(m.group(1))
                kind = m.group(2).lower()
                msg = m.group(3).strip()

                if "No such file or directory" in msg and '#include "' in msg:
                    continue

                is_err = "error" in kind
                cat = "syntax" if is_err else ("security" if "format" in msg.lower() else "bug")
                sev = "critical" if is_err else "major"
                findings.append(
                    StaticFinding(
                        title=f"{tool_label.upper()} {'Error' if is_err else 'Warning'}: {msg[:60]}",
                        category=cat,
                        severity=sev,
                        line=line_no,
                        rule_id=f"{tool_label}-{'ERR' if is_err else 'WARN'}",
                        message=msg,
                        source_tool=tool_label,
                        suggested_fix="Resolve the compiler diagnostic at the reported line.",
                    )
                )
        return findings

    async def _run_cppcheck(self, cppcheck_exe: str, file_path: str, std_flag: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, _, xml_text = await run_cli_command(
            [
                cppcheck_exe,
                "--enable=warning,style,performance,portability",
                f"--std={std_flag}",
                "--xml",
                "--xml-version=2",
                file_path,
            ],
            timeout=8.0,
        )

        if xml_text and xml_text.lstrip().startswith("<"):
            try:
                root = ET.fromstring(xml_text)
                for err in root.findall(".//error"):
                    err_id = err.attrib.get("id", "cppcheck")
                    raw_sev = err.attrib.get("severity", "warning").lower()
                    msg = err.attrib.get("msg", "Cppcheck diagnostic")
                    loc = err.find("location")
                    line_no = int(loc.attrib["line"]) if loc is not None and "line" in loc.attrib else None

                    sev = "critical" if raw_sev == "error" else "major" if raw_sev == "warning" else "minor"
                    cat = "performance" if raw_sev == "performance" else "bug" if raw_sev in ("error", "warning") else "style"
                    findings.append(
                        StaticFinding(
                            title=f"[Cppcheck:{err_id}] {msg[:60]}",
                            category=cat,
                            severity=sev,
                            line=line_no,
                            rule_id=err_id,
                            message=msg,
                            source_tool="cppcheck",
                            suggested_fix="Refactor to satisfy Cppcheck static analysis rule.",
                        )
                    )
            except Exception as exc:
                logger.warning(f"Failed parsing Cppcheck XML: {exc}")
        return findings

    async def _run_clang_tidy(self, clang_tidy_exe: str, file_path: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        _, out_text, _ = await run_cli_command(
            [
                clang_tidy_exe,
                file_path,
                "--checks=bugprone-*,clang-analyzer-*,cert-*,performance-*",
                "--",
            ],
            timeout=8.0,
        )

        if out_text:
            pattern = re.compile(r":(\d+):\d+:\s*(warning|error):\s*(.+?)\s*\[([^\]]+)\]", re.MULTILINE)
            for m in pattern.finditer(out_text):
                line_no = int(m.group(1))
                kind = m.group(2).lower()
                msg = m.group(3).strip()
                check_id = m.group(4).strip()
                findings.append(
                    StaticFinding(
                        title=f"[Clang-Tidy] {check_id}",
                        category="bug" if kind == "error" or "bugprone" in check_id else "maintainability",
                        severity="critical" if kind == "error" else "major",
                        line=line_no,
                        rule_id=check_id,
                        message=msg,
                        source_tool="clang-tidy",
                        suggested_fix=f"Resolve clang-tidy diagnostic '{check_id}'.",
                    )
                )
        return findings


class CAnalyzer(CBaseMixin, BaseStaticAnalyzer):
    """Dedicated C language analyzer focusing on GCC diagnostics, buffer overflows, format strings, and pointer safety."""

    def __init__(self):
        self.gcc_executable = shutil.which("gcc")
        self.cppcheck_executable = self._locate_tool(settings.CPPCHECK_PATH, "cppcheck")
        self.clang_tidy_executable = self._locate_tool(settings.CLANG_TIDY_PATH, "clang-tidy")

    def is_available(self) -> bool:
        return True

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tools: List[str] = []

        syntax_finding = self._check_delimiters(code, prefix="C")
        if syntax_finding:
            findings.append(syntax_finding)
            return StaticAnalysisResult(
                language="c",
                tool_used="c-syntax-parser",
                success=True,
                findings=findings,
                execution_time_ms=int((time.time() - start_time) * 1000),
            )

        async with temporary_source_file(code, extension=".c") as temp_file:
            if self.gcc_executable:
                tools.append("gcc")
                findings.extend(await self._run_compiler_syntax(self.gcc_executable, str(temp_file), ["-std=c11"], "gcc"))
            if self.cppcheck_executable:
                tools.append("cppcheck")
                findings.extend(await self._run_cppcheck(self.cppcheck_executable, str(temp_file), "c11"))
            if self.clang_tidy_executable:
                tools.append("clang-tidy")
                findings.extend(await self._run_clang_tidy(self.clang_tidy_executable, str(temp_file)))

        rule_findings = self._analyze_c_rules(code)
        seen = {(f.line, f.rule_id) for f in findings}
        for rf in rule_findings:
            if (rf.line, rf.rule_id) not in seen:
                seen.add((rf.line, rf.rule_id))
                findings.append(rf)
        tools.append("c-rule-engine")

        return StaticAnalysisResult(
            language="c",
            tool_used=", ".join(dict.fromkeys(tools)),
            success=True,
            findings=findings,
            execution_time_ms=int((time.time() - start_time) * 1000),
        )

    def _analyze_c_rules(self, code: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        lines = code.split("\n")

        unsafe_funcs = {
            "gets": ("Banned Function 'gets()' (CWE-242)", "critical", "gets() performs zero bounds checking and causes stack buffer overflows.", "Replace with fgets(buf, sizeof(buf), stdin)."),
            "strcpy": ("Unbounded String Copy 'strcpy()' (CWE-120)", "major", "strcpy() can overflow destination buffers.", "Use strncpy_s() or snprintf()."),
            "sprintf": ("Unbounded Formatting 'sprintf()' (CWE-134)", "major", "sprintf() writes without destination length validation.", "Use snprintf(buf, sizeof(buf), ...)."),
            "strcat": ("Unbounded Concatenation 'strcat()'", "major", "strcat() does not validate destination buffer bounds.", "Use strncat() with explicit remaining capacity."),
        }

        has_malloc = bool(re.search(r"\b(?:malloc|calloc|realloc)\s*\(", code))
        has_free = bool(re.search(r"\bfree\s*\(", code))

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if clean.startswith("//") or clean.startswith("/*"):
                continue

            for fn, (title, sev, msg, fix) in unsafe_funcs.items():
                if re.search(rf"\b{fn}\s*\(", clean):
                    findings.append(
                        StaticFinding(
                            title=title,
                            category="security",
                            severity=sev,
                            line=idx,
                            rule_id=f"c-unsafe-{fn}",
                            message=msg,
                            source_tool="c-rule-engine",
                            suggested_fix=fix,
                        )
                    )

            # Unbounded scanf("%s", ...)
            if re.search(r'\bscanf\s*\(\s*"[^"]*%s', clean):
                findings.append(
                    StaticFinding(
                        title="Unbounded String Input in scanf(\"%s\") (Buffer Overflow)",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="c-scanf-unbounded",
                        message="scanf(\"%s\", buf) reads unlimited characters until whitespace, causing buffer overflows.",
                        source_tool="c-rule-engine",
                        suggested_fix="Specify a maximum width specifier (e.g., \"%63s\") or use fgets().",
                    )
                )

            # Format string vulnerability: printf(user_var) without format literal
            if re.search(r"\bprintf\s*\(\s*[a-zA-Z_]\w*\s*\)", clean):
                findings.append(
                    StaticFinding(
                        title="Format String Vulnerability in printf() (CWE-134)",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="c-format-string",
                        message="Passing a non-constant variable directly as the format string to printf() permits format-string memory reads/writes.",
                        source_tool="c-rule-engine",
                        suggested_fix="Use printf(\"%s\", variable) with a constant format literal.",
                    )
                )

            # malloc() without NULL pointer check
            if re.search(r"\b(?:malloc|calloc)\s*\(", clean):
                window = "\n".join(lines[idx - 1 : min(len(lines), idx + 5)])
                if "NULL" not in window and "!" not in window and "== 0" not in window:
                    findings.append(
                        StaticFinding(
                            title="Unchecked Heap Allocation Return Pointer",
                            category="bug",
                            severity="major",
                            line=idx,
                            rule_id="c-unchecked-malloc",
                            message="malloc()/calloc() returns NULL on allocation failure; dereferencing without a NULL check crashes with SIGSEGV.",
                            source_tool="c-rule-engine",
                            suggested_fix="Check `if (ptr == NULL)` immediately after allocation and handle OOM safely.",
                        )
                    )

        if has_malloc and not has_free:
            findings.append(
                StaticFinding(
                    title="Potential Heap Memory Leak (malloc without free)",
                    category="bug",
                    severity="major",
                    line=1,
                    rule_id="c-memory-leak",
                    message="Heap memory allocated via malloc()/calloc() has no corresponding free() call in this unit.",
                    source_tool="c-rule-engine",
                    suggested_fix="Ensure every heap allocation path calls free(ptr) before returning.",
                )
            )

        return findings
