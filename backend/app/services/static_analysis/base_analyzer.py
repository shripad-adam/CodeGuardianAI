"""Abstract base class, shared CLI runner, and data transfer models for static analysis."""
from abc import ABC, abstractmethod
import asyncio
import logging
import subprocess
from typing import List, Optional, Tuple
from pydantic import BaseModel, Field

logger = logging.getLogger("codeguardian.static.base")


async def run_cli_command(
    args: List[str],
    timeout: float = 8.0,
) -> Tuple[int, str, str]:
    """
    Execute an external linter/compiler CLI safely in a worker thread via subprocess.run.
    Works reliably across all Windows and POSIX asyncio event loops (including uvicorn --reload).
    Returns (returncode, stdout, stderr).
    """
    def _exec() -> Tuple[int, str, str]:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="ignore",
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout or "", proc.stderr or ""

    try:
        return await asyncio.to_thread(_exec)
    except subprocess.TimeoutExpired:
        logger.warning(f"CLI command timed out after {timeout}s: {args[0]}")
        return -1, "", f"Command timed out after {timeout}s"
    except Exception as exc:
        logger.warning(f"CLI execution failed for {args[0]}: {exc}")
        return -1, "", str(exc)


class StaticFinding(BaseModel):
    """Normalized finding extracted from a deterministic static analyzer."""
    title: str = Field(description="Concise description of the static check violation")
    category: str = Field(
        default="maintainability",
        description="Category: syntax, bug, security, performance, maintainability, style, duplication, complexity"
    )
    severity: str = Field(
        default="minor",
        description="Severity: critical, major, minor, info"
    )
    line: Optional[int] = Field(default=None, description="1-indexed line number in source code")
    column: Optional[int] = Field(default=None, description="1-indexed column number in source code")
    rule_id: str = Field(description="Linter rule code or compiler warning tag, e.g. E501, F401, no-unused-vars")
    message: str = Field(description="Raw or detailed diagnostic explanation")
    source_tool: str = Field(description="Name of tool: ruff, pylint, bandit, eslint, javac, pmd, gcc, g++, cppcheck, clang-tidy, ast-parser")
    suggested_fix: Optional[str] = Field(default=None, description="Deterministic recommendation if available")


class StaticAnalysisResult(BaseModel):
    """Aggregated output from a language analyzer execution."""
    language: str
    tool_used: str
    success: bool
    findings: List[StaticFinding] = Field(default_factory=list)
    execution_time_ms: int = 0
    error_message: Optional[str] = None


class BaseStaticAnalyzer(ABC):
    """Abstract contract for all programming language static analyzers."""

    @abstractmethod
    async def analyze(self, code: str) -> StaticAnalysisResult:
        """Execute deterministic static analysis on the provided source code string."""
        pass

    @abstractmethod
    def is_available(self) -> bool:
        """Check whether the binary CLI tool for this analyzer is present on the system PATH."""
        pass
