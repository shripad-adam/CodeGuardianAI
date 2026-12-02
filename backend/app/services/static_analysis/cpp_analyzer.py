"""Deterministic C++ static code analyzer using g++, Cppcheck/Clang-Tidy adapters, and RAII/memory rules."""
import re
import shutil
import time
from typing import List

from app.config import settings
from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
)
from app.services.static_analysis.c_analyzer import CBaseMixin
from app.services.static_analysis.temp_manager import temporary_source_file


class CppAnalyzer(CBaseMixin, BaseStaticAnalyzer):
    """
    C++ code analyzer combining:
    - Delimiter structural parser
    - g++ -std=c++17 -fsyntax-only -Wall -Wextra compiler diagnostics
    - Cppcheck & Clang-Tidy CLI adapters
    - Deterministic memory safety, RAII, and modern C++ rules
    """

    def __init__(self):
        self.clang_tidy_executable = self._locate_tool(settings.CLANG_TIDY_PATH, "clang-tidy")
        self.cppcheck_executable = self._locate_tool(settings.CPPCHECK_PATH, "cppcheck")
        self.gpp_executable = shutil.which("g++") or shutil.which("gcc")

    def is_available(self) -> bool:
        return True

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tools: List[str] = []

        syntax_finding = self._check_delimiters(code, prefix="CPP")
        if syntax_finding:
            findings.append(syntax_finding)
            return StaticAnalysisResult(
                language="cpp",
                tool_used="cpp-syntax-parser",
                success=True,
                findings=findings,
                execution_time_ms=int((time.time() - start_time) * 1000),
            )

        async with temporary_source_file(code, extension=".cpp") as temp_file:
            if self.gpp_executable:
                tools.append("g++")
                findings.extend(
                    await self._run_compiler_syntax(self.gpp_executable, str(temp_file), ["-std=c++17"], "g++")
                )
            if self.cppcheck_executable:
                tools.append("cppcheck")
                findings.extend(await self._run_cppcheck(self.cppcheck_executable, str(temp_file), "c++17"))
            if self.clang_tidy_executable:
                tools.append("clang-tidy")
                findings.extend(await self._run_clang_tidy(self.clang_tidy_executable, str(temp_file)))

        rule_findings = self._analyze_cpp_security_and_bugs(code)
        seen = {(f.line, f.rule_id) for f in findings}
        for rf in rule_findings:
            if (rf.line, rf.rule_id) not in seen:
                seen.add((rf.line, rf.rule_id))
                findings.append(rf)
        tools.append("cpp-rule-engine")

        return StaticAnalysisResult(
            language="cpp",
            tool_used=", ".join(dict.fromkeys(tools)),
            success=True,
            findings=findings,
            execution_time_ms=int((time.time() - start_time) * 1000),
        )

    def _analyze_cpp_security_and_bugs(self, code: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        lines = code.split("\n")

        unsafe_funcs = {
            "gets": (
                "Banned Function 'gets()' (CWE-242)",
                "critical",
                "gets() provides no bounds checking and is the root cause of classic buffer overflows. It was removed in C11.",
                "Replace with fgets() or std::string with std::getline().",
            ),
            "strcpy": (
                "Unbounded String Copy 'strcpy()' (CWE-120)",
                "major",
                "strcpy() does not check destination buffer boundaries, risking stack/heap buffer overflow.",
                "Use strncpy_s, strlcpy, or modern std::string.",
            ),
            "sprintf": (
                "Unbounded Formatting 'sprintf()' (CWE-134)",
                "major",
                "sprintf() writes without length boundary validation, risking memory corruption.",
                "Use snprintf() or std::ostringstream in modern C++.",
            ),
            "strcat": (
                "Unbounded String Concatenation 'strcat()'",
                "major",
                "strcat() does not guarantee bounds checking on destination arrays.",
                "Use strncat() or std::string operator+=.",
            ),
        }

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if clean.startswith("//") or clean.startswith("/*"):
                continue

            for func_name, (title, sev, msg, fix) in unsafe_funcs.items():
                if re.search(rf"\b{func_name}\s*\(", clean):
                    findings.append(
                        StaticFinding(
                            title=title,
                            category="security",
                            severity=sev,
                            line=idx,
                            rule_id=f"security-unsafe-{func_name}",
                            message=msg,
                            source_tool="cpp-rule-engine",
                            suggested_fix=fix,
                        )
                    )

            if re.search(r"\bNULL\b", clean):
                findings.append(
                    StaticFinding(
                        title="Legacy NULL Pointer Usage",
                        category="style",
                        severity="info",
                        line=idx,
                        rule_id="modernize-use-nullptr",
                        message="In modern C++ (C++11 and newer), 'nullptr' provides type-safe null pointer semantics instead of integer 0 or NULL macro.",
                        source_tool="cpp-rule-engine",
                        suggested_fix="Replace 'NULL' with 'nullptr'.",
                    )
                )

            if re.search(r"\bnew\s+[a-zA-Z0-9_]+", clean) and not re.search(
                r"std::unique_ptr|std::shared_ptr|make_unique|make_shared", clean
            ):
                findings.append(
                    StaticFinding(
                        title="Raw 'new' Allocation without RAII",
                        category="maintainability",
                        severity="minor",
                        line=idx,
                        rule_id="cppcoreguidelines-owning-memory",
                        message="Raw memory allocation requires manual 'delete' and easily leads to memory leaks on exceptions.",
                        source_tool="cpp-rule-engine",
                        suggested_fix="Use RAII wrappers such as std::unique_ptr or std::make_unique.",
                    )
                )

            if "using namespace std;" in clean:
                findings.append(
                    StaticFinding(
                        title="Global 'using namespace std;' Directive",
                        category="maintainability",
                        severity="info",
                        line=idx,
                        rule_id="google-build-using-namespace",
                        message="Importing the entire std namespace risks silent symbol collisions across headers and libraries.",
                        source_tool="cpp-rule-engine",
                        suggested_fix="Qualify standard symbols explicitly (e.g., std::vector, std::string).",
                    )
                )

        return findings
