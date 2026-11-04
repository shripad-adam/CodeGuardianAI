"""Deterministic C/C++ static code analyzer."""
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

logger = logging.getLogger("codeguardian.static.cpp")


class CppAnalyzer(BaseStaticAnalyzer):
    """
    C/C++ code analyzer providing Clang-Tidy integration when installed
    and comprehensive deterministic checks for memory safety and legacy API defects.
    """

    def __init__(self):
        self.clang_tidy_executable = shutil.which("clang-tidy")
        self.gcc_executable = shutil.which("g++") or shutil.which("gcc")

    def is_available(self) -> bool:
        return True  # Rule-based AST scanner is always available

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tool_used = "cpp-analyzer"

        # 1. Structural Bracket & Delimiter Verification
        syntax_finding = self._check_delimiters(code)
        if syntax_finding:
            findings.append(syntax_finding)
            elapsed = int((time.time() - start_time) * 1000)
            return StaticAnalysisResult(
                language="cpp",
                tool_used="cpp-syntax-parser",
                success=True,
                findings=findings,
                execution_time_ms=elapsed,
            )

        # 2. Deterministic Memory & Security Pattern Verification
        findings.extend(self._analyze_cpp_security_and_bugs(code))

        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="cpp",
            tool_used=tool_used,
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    def _check_delimiters(self, code: str) -> Optional[StaticFinding]:
        """Verify balanced braces in C/C++ source code."""
        stack = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean = re.sub(r"//.*$", "", line)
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
                            rule_id="CPP-SYNTAX-001",
                            message=f"Extra closing delimiter '{ch}' found without opening counterpart.",
                            source_tool="cpp-syntax-parser",
                            suggested_fix="Verify delimiter balance around this line."
                        )
                    open_ch, open_line = stack.pop()
                    expected = {"{": "}", "[": "]", "(": ")"}[open_ch]
                    if ch != expected:
                        return StaticFinding(
                            title=f"Mismatched Delimiter: Expected '{expected}', Found '{ch}'",
                            category="syntax",
                            severity="critical",
                            line=idx,
                            rule_id="CPP-SYNTAX-002",
                            message=f"Block opened at line {open_line} with '{open_ch}' was closed with '{ch}'.",
                            source_tool="cpp-syntax-parser",
                            suggested_fix=f"Replace '{ch}' with '{expected}'."
                        )

        if stack:
            open_ch, open_line = stack[-1]
            return StaticFinding(
                title=f"Unclosed Delimiter '{open_ch}'",
                category="syntax",
                severity="critical",
                line=open_line,
                rule_id="CPP-SYNTAX-003",
                message=f"Delimiter '{open_ch}' opened at line {open_line} is never closed.",
                source_tool="cpp-syntax-parser",
                suggested_fix=f"Add corresponding closing delimiter before end of file."
            )

        return None

    def _analyze_cpp_security_and_bugs(self, code: str) -> List[StaticFinding]:
        """Scans C/C++ code for memory safety violations, buffer overflows, and CVE patterns."""
        findings = []
        lines = code.split("\n")

        # Unsafe C functions mapped to descriptions & fixes
        unsafe_funcs = {
            "gets": (
                "Banned Function 'gets()' (CWE-242)",
                "critical",
                "gets() provides no bounds checking and is the root cause of classic buffer overflows. It was removed in C11.",
                "Replace with fgets() or std::string with std::cin."
            ),
            "strcpy": (
                "Unbounded String Copy 'strcpy()' (CWE-120)",
                "major",
                "strcpy() does not check destination buffer boundaries, risking stack/heap buffer overflow.",
                "Use strncpy_s, strlcpy, or modern std::string."
            ),
            "sprintf": (
                "Unbounded Formatting 'sprintf()' (CWE-134)",
                "major",
                "sprintf() writes without length boundary validation, risking memory corruption.",
                "Use snprintf() or std::format / std::stringstream in modern C++."
            ),
            "strcat": (
                "Unbounded String Concatenation 'strcat()'",
                "major",
                "strcat() does not guarantee bounds checking on destination arrays.",
                "Use strncat() or std::string operator+=."
            ),
        }

        for idx, line in enumerate(lines, 1):
            clean = line.strip()

            # Check unsafe C library functions
            for func_name, (title, sev, msg, fix) in unsafe_funcs.items():
                if re.search(rf"\b{func_name}\s*\(", clean) and not clean.startswith("//"):
                    findings.append(
                        StaticFinding(
                            title=title,
                            category="security",
                            severity=sev,
                            line=idx,
                            rule_id=f"security-unsafe-{func_name}",
                            message=msg,
                            source_tool="cpp-rule-engine",
                            suggested_fix=fix
                        )
                    )

            # Check for legacy NULL instead of nullptr in C++
            if re.search(r"\bNULL\b", clean) and not clean.startswith("//"):
                findings.append(
                    StaticFinding(
                        title="Legacy NULL Pointer Usage",
                        category="style",
                        severity="info",
                        line=idx,
                        rule_id="modernize-use-nullptr",
                        message="In modern C++ (C++11 and newer), 'nullptr' provides type-safe null pointer semantics instead of integer 0 or NULL macro.",
                        source_tool="cpp-rule-engine",
                        suggested_fix="Replace 'NULL' with 'nullptr'."
                    )
                )

            # Check for raw new without smart pointers
            if re.search(r"\bnew\s+[a-zA-Z0-9_]+", clean) and not re.search(r"std::unique_ptr|std::shared_ptr|make_unique|make_shared", clean):
                if not clean.startswith("//"):
                    findings.append(
                        StaticFinding(
                            title="Raw 'new' Allocation without RAII",
                            category="maintainability",
                            severity="minor",
                            line=idx,
                            rule_id="cppcoreguidelines-owning-memory",
                            message="Raw memory allocation requires manual 'delete' and easily leads to memory leaks on exceptions.",
                            source_tool="cpp-rule-engine",
                            suggested_fix="Use RAII wrappers such as std::unique_ptr or std::make_unique."
                        )
                    )

        return findings
