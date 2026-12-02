"""Automatic programming language, framework, and project-type detector."""
import json
import re
from typing import Dict, List, Optional, Tuple


SUPPORTED_PROJECT_TYPES = {
    "java",
    "python",
    "javascript",
    "react",
    "nodejs",
    "c",
    "cpp",
    "mern",
}


class ProjectDetector:
    """Detects language, frameworks, and canonical project type for snippets and repositories."""

    @classmethod
    def detect_snippet(
        cls,
        code: str,
        file_name: Optional[str] = None,
        requested_language: str = "auto",
    ) -> Dict[str, object]:
        """
        Resolve canonical project_type, base editor language, and detected frameworks
        for a single source file or snippet.
        """
        req = (requested_language or "auto").strip().lower()
        ext = cls._get_extension(file_name)
        frameworks = cls._detect_frameworks_from_code(code)

        # Normalize aliases if user explicitly picked a project type
        explicit_map = {
            "java": ("java", "java"),
            "python": ("python", "python"),
            "py": ("python", "python"),
            "javascript": ("javascript", "javascript"),
            "js": ("javascript", "javascript"),
            "typescript": ("javascript", "javascript"),
            "ts": ("javascript", "javascript"),
            "react": ("react", "javascript"),
            "reactjs": ("react", "javascript"),
            "react.js": ("react", "javascript"),
            "jsx": ("react", "javascript"),
            "tsx": ("react", "javascript"),
            "node": ("nodejs", "javascript"),
            "nodejs": ("nodejs", "javascript"),
            "node.js": ("nodejs", "javascript"),
            "express": ("nodejs", "javascript"),
            "c": ("c", "c"),
            "cpp": ("cpp", "cpp"),
            "c++": ("cpp", "cpp"),
            "mern": ("mern", "javascript"),
            "mern stack": ("mern", "javascript"),
        }

        if req != "auto" and req in explicit_map:
            project_type, base_lang = explicit_map[req]
            # Upgrade plain javascript to react/nodejs/mern if explicitly clear in frameworks?
            # Respect explicit selection, just enrich detected_frameworks.
            return {
                "project_type": project_type,
                "language": base_lang,
                "detected_frameworks": frameworks or [project_type.upper()],
                "auto_detected": False,
            }

        # Auto-detection by extension + code signatures
        project_type, base_lang = cls._classify_code_and_ext(code, ext, frameworks)
        return {
            "project_type": project_type,
            "language": base_lang,
            "detected_frameworks": frameworks or [project_type.upper()],
            "auto_detected": True,
        }

    @classmethod
    def detect_repository(
        cls,
        file_paths: List[str],
        manifest_contents: Dict[str, str],
        sample_contents: Dict[str, str],
    ) -> Dict[str, object]:
        """
        Classify a multi-file repository across the 8 supported project types:
        Java, Python, JavaScript, React.js, Node.js, C, C++, MERN Stack.
        """
        frameworks = set()
        has_react = False
        has_express_or_node = False
        has_mongo = False
        ext_counts: Dict[str, int] = {}

        for p in file_paths:
            ext = cls._get_extension(p)
            if ext:
                ext_counts[ext] = ext_counts.get(ext, 0) + 1

        # 1. Inspect package.json files (root, client/, server/, frontend/, backend/, etc.)
        for path, raw_json in manifest_contents.items():
            lower_path = path.lower()
            if lower_path.endswith("package.json"):
                try:
                    pkg = json.loads(raw_json)
                    deps = {}
                    deps.update(pkg.get("dependencies") or {})
                    deps.update(pkg.get("devDependencies") or {})
                    dep_keys = {k.lower() for k in deps.keys()}

                    if "react" in dep_keys or "react-dom" in dep_keys or "next" in dep_keys:
                        has_react = True
                        frameworks.add("React.js")
                    if "express" in dep_keys or "fastify" in dep_keys or "koa" in dep_keys or "nestjs" in dep_keys:
                        has_express_or_node = True
                        frameworks.add("Express.js" if "express" in dep_keys else "Node.js")
                    if "mongoose" in dep_keys or "mongodb" in dep_keys:
                        has_mongo = True
                        frameworks.add("MongoDB/Mongoose")
                    if "vite" in dep_keys:
                        frameworks.add("Vite")
                    if "tailwindcss" in dep_keys:
                        frameworks.add("Tailwind CSS")
                except Exception:
                    pass
            elif lower_path.endswith("requirements.txt") or lower_path.endswith("pyproject.toml"):
                low = raw_json.lower()
                if "fastapi" in low:
                    frameworks.add("FastAPI")
                if "django" in low:
                    frameworks.add("Django")
                if "flask" in low:
                    frameworks.add("Flask")
                if "pymongo" in low or "motor" in low:
                    has_mongo = True
                    frameworks.add("MongoDB")
            elif lower_path.endswith("pom.xml") or lower_path.endswith("build.gradle"):
                low = raw_json.lower()
                if "spring" in low:
                    frameworks.add("Spring Boot")

        # 2. Inspect sample code snippets for framework hints
        for path, content in sample_contents.items():
            for fw in cls._detect_frameworks_from_code(content):
                frameworks.add(fw)
                if fw in ("React.js", "React Hooks"):
                    has_react = True
                if fw in ("Express.js", "Node.js"):
                    has_express_or_node = True
                if fw == "MongoDB/Mongoose":
                    has_mongo = True

        # 3. Determine primary repository project_type
        if (has_react and has_express_or_node and has_mongo) or (
            has_react and has_express_or_node and any("mongo" in f.lower() for f in frameworks)
        ):
            project_type = "mern"
        elif has_react and has_express_or_node:
            # Full-stack JS/React+Node repo (treat as MERN if any MongoDB signal exists, else check dominant)
            project_type = "mern" if has_mongo else "react"
        elif has_react or ext_counts.get(".jsx", 0) + ext_counts.get(".tsx", 0) > 0:
            project_type = "react"
        elif has_express_or_node:
            project_type = "nodejs"
        else:
            # Fallback to dominant file extensions
            py_cnt = ext_counts.get(".py", 0)
            java_cnt = ext_counts.get(".java", 0)
            js_cnt = ext_counts.get(".js", 0) + ext_counts.get(".ts", 0) + ext_counts.get(".mjs", 0)
            cpp_cnt = ext_counts.get(".cpp", 0) + ext_counts.get(".cc", 0) + ext_counts.get(".hpp", 0)
            c_cnt = ext_counts.get(".c", 0)

            counts = [
                ("python", py_cnt),
                ("java", java_cnt),
                ("javascript", js_cnt),
                ("cpp", cpp_cnt),
                ("c", c_cnt),
            ]
            counts.sort(key=lambda x: x[1], reverse=True)
            project_type = counts[0][0] if counts[0][1] > 0 else "javascript"

        return {
            "project_type": project_type,
            "detected_frameworks": sorted(frameworks) if frameworks else [project_type.upper()],
        }

    @classmethod
    def _classify_code_and_ext(
        cls,
        code: str,
        ext: str,
        frameworks: List[str],
    ) -> Tuple[str, str]:
        if ext == ".py":
            return "python", "python"
        if ext == ".java":
            return "java", "java"
        if ext in (".jsx", ".tsx"):
            return "react", "javascript"
        if ext in (".cpp", ".cc", ".cxx", ".hpp"):
            return "cpp", "cpp"
        if ext == ".c":
            return "c", "c"

        # Content-based detection
        if "MongoDB/Mongoose" in frameworks and ("Express.js" in frameworks or "React.js" in frameworks):
            return "mern", "javascript"
        if "React.js" in frameworks or "React Hooks" in frameworks:
            return "react", "javascript"
        if "Express.js" in frameworks or "Node.js" in frameworks:
            return "nodejs", "javascript"

        if re.search(r"\bpublic\s+class\b|\bSystem\.out\.print|\bimport\s+java\.", code):
            return "java", "java"

        if re.search(r"#include\s*<iostream>|\bstd::|\bnamespace\s+\w+|\bclass\s+\w+\s*\{|\bstd::unique_ptr", code):
            return "cpp", "cpp"

        if re.search(r"#include\s*<(?:stdio|stdlib|string|stdint)\.h>|\bprintf\s*\(|\bmalloc\s*\(", code):
            return "c", "c"

        if re.search(r"^\s*(?:def|class|async\s+def)\s+\w+\s*\(.*\)\s*:|^\s*(?:from\s+\w+\s+import|import\s+\w+)\b", code, re.MULTILINE):
            return "python", "python"

        if ext in (".js", ".ts", ".mjs", ".cjs") or re.search(r"\b(?:function|const|let|var|export|import)\b", code):
            return "javascript", "javascript"

        return "python", "python"

    @staticmethod
    def _get_extension(file_name: Optional[str]) -> str:
        if not file_name or "." not in file_name:
            return ""
        return "." + file_name.rsplit(".", 1)[-1].lower()

    @staticmethod
    def _detect_frameworks_from_code(code: str) -> List[str]:
        fws: List[str] = []
        if re.search(r"""from\s+['"]react['"]|require\(['"]react['"]\)|useState\s*\(|useEffect\s*\(|<[A-Z][A-Za-z0-9]*[\s/>]""", code):
            fws.append("React.js")
        if re.search(r"\buse(?:State|Effect|Memo|Callback|Ref|Context|Reducer)\s*\(", code):
            fws.append("React Hooks")
        if re.search(r"""require\(['"]express['"]\)|from\s+['"]express['"]|app\.(?:get|post|put|delete|use)\s*\(""", code):
            fws.append("Express.js")
        if re.search(r"""require\(['"](?:fs|path|http|child_process|crypto|os)['"]\)|from\s+['"](?:node:)?(?:fs|path|http|child_process)['"]|process\.env\b|module\.exports\b""", code):
            fws.append("Node.js")
        if re.search(r"""require\(['"]mongoose['"]\)|from\s+['"]mongoose['"]|mongoose\.(?:connect|Schema|model)|MongoClient|\$where|\$regex""", code):
            fws.append("MongoDB/Mongoose")
        if re.search(r"\bFastAPI\b|from\s+fastapi\s+import", code):
            fws.append("FastAPI")
        if re.search(r"from\s+flask\s+import|Flask\(__name__\)", code):
            fws.append("Flask")
        if re.search(r"from\s+django|django\.db", code):
            fws.append("Django")
        if re.search(r"@RestController|@SpringBootApplication|org\.springframework", code):
            fws.append("Spring Boot")
        return list(dict.fromkeys(fws))
