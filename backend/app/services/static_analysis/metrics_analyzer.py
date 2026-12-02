"""Deterministic Cyclomatic Complexity & Duplicate Code Metrics Engine."""
import ast
from collections import defaultdict
import hashlib
import re
from typing import Any, Dict, List, Optional, Tuple

from app.models.review import CodeMetricsSummary
from app.services.static_analysis.base_analyzer import StaticFinding


class MetricsAnalyzer:
    """Computes McCabe cyclomatic complexity and token-window duplicate code across languages."""

    COMPLEXITY_WARN_THRESHOLD = 10
    COMPLEXITY_CRIT_THRESHOLD = 20
    INTRA_DUPLICATE_WINDOW = 5
    CROSS_DUPLICATE_WINDOW = 6

    @classmethod
    def analyze_code_metrics(
        cls,
        code: str,
        language: str,
        file_name: Optional[str] = None,
    ) -> Tuple[CodeMetricsSummary, List[StaticFinding]]:
        """Analyze cyclomatic complexity and intra-file code duplication."""
        lang = language.lower()
        if lang == "python":
            functions = cls._python_complexity(code)
        else:
            functions = cls._brace_lang_complexity(code)

        findings: List[StaticFinding] = []
        high_complexity: List[Dict[str, Any]] = []

        for fn in functions:
            comp = fn["complexity"]
            if comp > cls.COMPLEXITY_WARN_THRESHOLD:
                is_crit = comp > cls.COMPLEXITY_CRIT_THRESHOLD
                severity = "critical" if is_crit else "major"
                level = "very-high" if is_crit else "high"
                high_complexity.append({**fn, "level": level})
                findings.append(
                    StaticFinding(
                        title=f"High Cyclomatic Complexity in '{fn['name']}' (CC={comp})",
                        category="complexity",
                        severity=severity,
                        line=fn["line"],
                        rule_id="METRICS-CC-001",
                        message=(
                            f"Function '{fn['name']}' has a cyclomatic complexity of {comp}, "
                            f"exceeding the recommended threshold of {cls.COMPLEXITY_WARN_THRESHOLD}."
                        ),
                        source_tool="metrics-engine",
                        suggested_fix=(
                            "Decompose nested conditionals and loops into smaller single-purpose helper "
                            "functions or use early returns/dispatch tables."
                        ),
                    )
                )

        if functions:
            avg_cc = round(sum(f["complexity"] for f in functions) / len(functions), 2)
            max_cc = max(f["complexity"] for f in functions)
        else:
            # File-level fallback complexity estimate
            branch_count = cls._count_branches_in_text(code, is_python=(lang == "python"))
            avg_cc = float(1 + branch_count)
            max_cc = 1 + branch_count

        dup_info, dup_findings = cls._detect_intra_file_duplicates(code, file_name=file_name)
        findings.extend(dup_findings)

        summary = CodeMetricsSummary(
            cyclomatic_complexity_avg=avg_cc,
            max_cyclomatic_complexity=max_cc,
            function_count=len(functions),
            high_complexity_functions=high_complexity[:15],
            duplication_percentage=dup_info["duplication_percentage"],
            duplicate_blocks_count=dup_info["duplicate_blocks_count"],
            duplicate_blocks=dup_info["duplicate_blocks"],
        )
        return summary, findings

    @classmethod
    def _python_complexity(cls, code: str) -> List[Dict[str, Any]]:
        """Compute exact AST-based McCabe cyclomatic complexity for Python functions."""
        try:
            tree = ast.parse(code)
        except SyntaxError:
            return []

        results: List[Dict[str, Any]] = []
        branch_nodes = (
            ast.If,
            ast.For,
            ast.AsyncFor,
            ast.While,
            ast.ExceptHandler,
            ast.With,
            ast.AsyncWith,
            ast.IfExp,
            ast.Assert,
        )

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                complexity = 1
                for sub in ast.walk(node):
                    # Avoid double-counting nested inner functions inside outer function
                    if sub is not node and isinstance(sub, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        continue
                    if isinstance(sub, branch_nodes):
                        complexity += 1
                    elif isinstance(sub, ast.BoolOp):
                        complexity += max(0, len(sub.values) - 1)
                    elif isinstance(sub, ast.comprehension):
                        complexity += 1 + len(sub.ifs)
                    elif hasattr(ast, "match_case") and isinstance(sub, ast.match_case):
                        complexity += 1

                results.append({
                    "name": node.name,
                    "line": node.lineno,
                    "complexity": complexity,
                })

        return sorted(results, key=lambda x: x["line"])

    @classmethod
    def _brace_lang_complexity(cls, code: str) -> List[Dict[str, Any]]:
        """Compute function-level cyclomatic complexity for C/C++/Java/JS/TS/React/Node."""
        cleaned = cls._strip_comments_and_strings(code)
        lines = cleaned.split("\n")

        # Regex matching common function/method signatures
        fn_patterns = [
            # JS/TS function declaration or export
            re.compile(r"\b(?:async\s+)?function\s+([a-zA-Z_$][\w$]*)\s*\("),
            # Arrow / const function: const foo = (...) => {
            re.compile(r"\b(?:const|let|var)\s+([a-zA-Z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[a-zA-Z_$][\w$]*)\s*=>\s*\{"),
            # Java/C/C++ method/function definitions with return type
            re.compile(r"^\s*(?:(?:public|private|protected|static|final|synchronized|inline|virtual|extern|async)\s+)*[a-zA-Z_][\w:<>\[\]*&\s]+\s+([a-zA-Z_]\w*)\s*\([^;]*\)\s*(?:const\s*)?\{"),
            # React/JS class or object shorthand method: handleClick(e) {
            re.compile(r"^\s*(?:async\s+)?([a-zA-Z_$][\w$]*)\s*\([^;]*\)\s*\{"),
        ]
        ignored_names = {"if", "for", "while", "switch", "catch", "else", "return", "sizeof", "typeof"}

        functions: List[Dict[str, Any]] = []
        i = 0
        n = len(lines)

        while i < n:
            line = lines[i]
            matched_name: Optional[str] = None
            for pat in fn_patterns:
                m = pat.search(line)
                if m:
                    candidate = m.group(1)
                    if candidate not in ignored_names:
                        matched_name = candidate
                        break

            if matched_name and "{" in line:
                start_line = i + 1
                depth = line.count("{") - line.count("}")
                body_lines = [line]
                j = i + 1
                while j < n and depth > 0:
                    depth += lines[j].count("{") - lines[j].count("}")
                    body_lines.append(lines[j])
                    j += 1

                body_text = "\n".join(body_lines)
                cc = 1 + cls._count_branches_in_text(body_text, is_python=False)
                functions.append({
                    "name": matched_name,
                    "line": start_line,
                    "complexity": cc,
                })
                i = max(i + 1, j)
            else:
                i += 1

        return functions

    @staticmethod
    def _strip_comments_and_strings(code: str) -> str:
        """Replace string literals and comments while keeping line numbers aligned."""
        # Preserve newlines inside multi-line comments
        def _keep_newlines(match: re.Match) -> str:
            return "\n" * match.group(0).count("\n")

        no_block = re.sub(r"/\*[\s\S]*?\*/", _keep_newlines, code)
        no_line = re.sub(r"//.*", "", no_block)
        no_strings = re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'', '""', no_line)
        return no_strings

    @staticmethod
    def _count_branches_in_text(text: str, is_python: bool = False) -> int:
        if is_python:
            keywords = re.findall(r"\b(if|elif|for|while|except|and|or)\b", text)
            return len(keywords)
        keywords = re.findall(r"\b(if|for|while|case|catch)\b", text)
        logical_ops = re.findall(r"&&|\|\||\?", text)
        return len(keywords) + len(logical_ops)

    @classmethod
    def _normalize_lines(cls, code: str) -> List[Tuple[int, str]]:
        """Return [(1-based line_num, normalized_text)] filtering boilerplate lines."""
        normalized: List[Tuple[int, str]] = []
        for idx, raw in enumerate(code.split("\n"), 1):
            line = re.sub(r"\s+", " ", raw.strip())
            if not line:
                continue
            if line.startswith(("//", "#", "/*", "*", "*/", "import ", "from ", "#include", "package ", "using ")):
                continue
            if line in {"{", "}", "};", ");", "(", ")"}:
                continue
            if len(line) < 6:
                continue
            normalized.append((idx, line))
        return normalized

    @classmethod
    def _detect_intra_file_duplicates(
        cls,
        code: str,
        file_name: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], List[StaticFinding]]:
        """Detect repeated normalized code blocks within a single file."""
        norm = cls._normalize_lines(code)
        total_significant = len(norm)
        w = cls.INTRA_DUPLICATE_WINDOW
        if total_significant < w * 2:
            return {
                "duplication_percentage": 0.0,
                "duplicate_blocks_count": 0,
                "duplicate_blocks": [],
            }, []

        seen_hashes: Dict[str, List[Tuple[int, int, str]]] = defaultdict(list)
        for i in range(total_significant - w + 1):
            window = norm[i : i + w]
            block_text = "\n".join(line for _, line in window)
            digest = hashlib.sha256(block_text.encode("utf-8")).hexdigest()[:16]
            seen_hashes[digest].append((window[0][0], window[-1][0], block_text))

        duplicate_blocks: List[Dict[str, Any]] = []
        duplicated_line_indices = set()
        reported_ranges = set()

        for digest, occurrences in seen_hashes.items():
            if len(occurrences) < 2:
                continue
            first_start, first_end, snippet = occurrences[0]
            for occ_start, occ_end, _ in occurrences[1:]:
                # Ensure non-overlapping match
                if occ_start <= first_end:
                    continue
                range_key = (first_start // w, occ_start // w)
                if range_key in reported_ranges:
                    continue
                reported_ranges.add(range_key)
                duplicate_blocks.append({
                    "file_a": file_name or "current_file",
                    "line_a": first_start,
                    "file_b": file_name or "current_file",
                    "line_b": occ_start,
                    "lines_count": w,
                    "snippet": snippet[:300],
                })
                for ln in range(occ_start, occ_end + 1):
                    duplicated_line_indices.add(ln)

        total_lines = max(1, len(code.split("\n")))
        dup_pct = round(min(100.0, (len(duplicated_line_indices) / total_lines) * 100.0), 1)
        findings: List[StaticFinding] = []

        if duplicate_blocks:
            first_block = duplicate_blocks[0]
            sev = "major" if dup_pct >= 15.0 or len(duplicate_blocks) >= 3 else "minor"
            findings.append(
                StaticFinding(
                    title=f"Duplicate Code Detected ({len(duplicate_blocks)} repeated block(s))",
                    category="duplication",
                    severity=sev,
                    line=first_block["line_b"],
                    rule_id="METRICS-DUP-001",
                    message=(
                        f"Code block starting at line {first_block['line_b']} duplicates logic at "
                        f"line {first_block['line_a']} ({dup_pct}% file duplication)."
                    ),
                    source_tool="metrics-engine",
                    suggested_fix="Extract the repeated logic into a shared reusable function, hook, or utility module.",
                )
            )

        return {
            "duplication_percentage": dup_pct,
            "duplicate_blocks_count": len(duplicate_blocks),
            "duplicate_blocks": duplicate_blocks[:10],
        }, findings

    @classmethod
    def detect_cross_file_duplicates(
        cls,
        files: List[Tuple[str, str]],
    ) -> Dict[str, Any]:
        """Detect duplicated code blocks across multiple repository files."""
        w = cls.CROSS_DUPLICATE_WINDOW
        hash_index: Dict[str, List[Tuple[str, int, int, str]]] = defaultdict(list)
        total_lines = 0

        for file_path, content in files:
            total_lines += len(content.split("\n"))
            norm = cls._normalize_lines(content)
            if len(norm) < w:
                continue
            for i in range(len(norm) - w + 1):
                window = norm[i : i + w]
                block_text = "\n".join(line for _, line in window)
                digest = hashlib.sha256(block_text.encode("utf-8")).hexdigest()[:16]
                hash_index[digest].append((file_path, window[0][0], window[-1][0], block_text))

        duplicate_blocks: List[Dict[str, Any]] = []
        duplicated_file_lines = set()
        seen_pairs = set()

        for occurrences in hash_index.values():
            if len(occurrences) < 2:
                continue
            first_file, first_start, first_end, snippet = occurrences[0]
            for other_file, other_start, other_end, _ in occurrences[1:]:
                if first_file == other_file and other_start <= first_end:
                    continue
                pair_key = (first_file, first_start // w, other_file, other_start // w)
                if pair_key in seen_pairs:
                    continue
                seen_pairs.add(pair_key)
                duplicate_blocks.append({
                    "file_a": first_file,
                    "line_a": first_start,
                    "file_b": other_file,
                    "line_b": other_start,
                    "lines_count": w,
                    "snippet": snippet[:300],
                })
                for ln in range(other_start, other_end + 1):
                    duplicated_file_lines.add((other_file, ln))

        dup_pct = round(min(100.0, (len(duplicated_file_lines) / max(1, total_lines)) * 100.0), 1)
        return {
            "duplication_percentage": dup_pct,
            "duplicate_blocks_count": len(duplicate_blocks),
            "duplicate_blocks": duplicate_blocks[:20],
        }
