"""Factory class for instantiating language-specific static analyzers."""
from typing import Dict, Type
from app.core.exceptions import ValidationException
from app.services.static_analysis.base_analyzer import BaseStaticAnalyzer
from app.services.static_analysis.python_analyzer import PythonAnalyzer
from app.services.static_analysis.js_analyzer import JavaScriptAnalyzer
from app.services.static_analysis.java_analyzer import JavaAnalyzer
from app.services.static_analysis.cpp_analyzer import CppAnalyzer


class AnalyzerFactory:
    """Provides singleton or fresh instances of static analyzers based on code language."""

    _analyzers: Dict[str, BaseStaticAnalyzer] = {}

    @classmethod
    def get_analyzer(cls, language: str) -> BaseStaticAnalyzer:
        """Resolve and return appropriate BaseStaticAnalyzer instance."""
        lang_key = language.strip().lower()

        # Map language aliases
        alias_map = {
            "python": "python",
            "py": "python",
            "javascript": "javascript",
            "js": "javascript",
            "typescript": "javascript",
            "ts": "javascript",
            "jsx": "javascript",
            "tsx": "javascript",
            "java": "java",
            "c": "cpp",
            "cpp": "cpp",
            "c++": "cpp",
            "h": "cpp",
            "hpp": "cpp",
        }

        canonical_lang = alias_map.get(lang_key)
        if not canonical_lang:
            raise ValidationException(
                f"Unsupported language '{language}'. Supported languages are: "
                "python, javascript, java, cpp."
            )

        if canonical_lang not in cls._analyzers:
            if canonical_lang == "python":
                cls._analyzers[canonical_lang] = PythonAnalyzer()
            elif canonical_lang == "javascript":
                cls._analyzers[canonical_lang] = JavaScriptAnalyzer()
            elif canonical_lang == "java":
                cls._analyzers[canonical_lang] = JavaAnalyzer()
            elif canonical_lang == "cpp":
                cls._analyzers[canonical_lang] = CppAnalyzer()

        return cls._analyzers[canonical_lang]
