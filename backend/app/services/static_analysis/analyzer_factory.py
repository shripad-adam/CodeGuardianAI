"""Factory class for instantiating language and project-type static analyzers."""
from typing import Dict
from app.core.exceptions import ValidationException
from app.services.static_analysis.base_analyzer import BaseStaticAnalyzer
from app.services.static_analysis.c_analyzer import CAnalyzer
from app.services.static_analysis.cpp_analyzer import CppAnalyzer
from app.services.static_analysis.java_analyzer import JavaAnalyzer
from app.services.static_analysis.js_analyzer import JavaScriptAnalyzer
from app.services.static_analysis.mern_analyzer import MernAnalyzer
from app.services.static_analysis.node_analyzer import NodeAnalyzer
from app.services.static_analysis.python_analyzer import PythonAnalyzer
from app.services.static_analysis.react_analyzer import ReactAnalyzer


class AnalyzerFactory:
    """Provides analyzer instances for all 8 supported project types and language aliases."""

    _analyzers: Dict[str, BaseStaticAnalyzer] = {}

    @classmethod
    def get_analyzer(cls, language: str) -> BaseStaticAnalyzer:
        """Resolve and return appropriate BaseStaticAnalyzer instance."""
        lang_key = language.strip().lower()

        alias_map = {
            "python": "python",
            "py": "python",
            "javascript": "javascript",
            "js": "javascript",
            "typescript": "javascript",
            "ts": "javascript",
            "react": "react",
            "reactjs": "react",
            "react.js": "react",
            "jsx": "react",
            "tsx": "react",
            "node": "nodejs",
            "nodejs": "nodejs",
            "node.js": "nodejs",
            "express": "nodejs",
            "mern": "mern",
            "mern stack": "mern",
            "java": "java",
            "c": "c",
            "h": "c",
            "cpp": "cpp",
            "c++": "cpp",
            "cc": "cpp",
            "hpp": "cpp",
        }

        canonical = alias_map.get(lang_key)
        if not canonical:
            raise ValidationException(
                f"Unsupported project type / language '{language}'. Supported types are: "
                "java, python, javascript, react, nodejs, c, cpp, mern."
            )

        if canonical not in cls._analyzers:
            if canonical == "python":
                cls._analyzers[canonical] = PythonAnalyzer()
            elif canonical == "javascript":
                cls._analyzers[canonical] = JavaScriptAnalyzer()
            elif canonical == "react":
                cls._analyzers[canonical] = ReactAnalyzer()
            elif canonical == "nodejs":
                cls._analyzers[canonical] = NodeAnalyzer()
            elif canonical == "mern":
                cls._analyzers[canonical] = MernAnalyzer()
            elif canonical == "java":
                cls._analyzers[canonical] = JavaAnalyzer()
            elif canonical == "c":
                cls._analyzers[canonical] = CAnalyzer()
            elif canonical == "cpp":
                cls._analyzers[canonical] = CppAnalyzer()

        return cls._analyzers[canonical]
