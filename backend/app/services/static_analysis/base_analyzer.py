"""Abstract base class and data transfer models for static analysis."""
from abc import ABC, abstractmethod
from typing import List, Optional
from pydantic import BaseModel, Field


class StaticFinding(BaseModel):
    """Normalized finding extracted from a deterministic static analyzer."""
    title: str = Field(description="Concise description of the static check violation")
    category: str = Field(
        default="maintainability",
        description="Category: syntax, bug, security, maintainability, style"
    )
    severity: str = Field(
        default="minor",
        description="Severity: critical, major, minor, info"
    )
    line: Optional[int] = Field(default=None, description="1-indexed line number in source code")
    column: Optional[int] = Field(default=None, description="1-indexed column number in source code")
    rule_id: str = Field(description="Linter rule code or compiler warning tag, e.g. E501, F401, no-unused-vars")
    message: str = Field(description="Raw or detailed diagnostic explanation")
    source_tool: str = Field(description="Name of tool: ruff, pylint, eslint, checkstyle, clang-tidy, ast-parser")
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
