"""Deterministic React.js static analyzer using ESLint (React + Hooks) and JSX rules."""
import re
import time
from typing import List

from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
)
from app.services.static_analysis.js_analyzer import ESLintRunnerMixin


class ReactAnalyzer(ESLintRunnerMixin, BaseStaticAnalyzer):
    """Analyzes React.js / JSX components for Hooks rules, XSS, re-render bottlenecks, and state bugs."""

    def is_available(self) -> bool:
        return True

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tools: List[str] = []

        # 1. Run ESLint with React & React Hooks plugins on .jsx temp file
        eslint_findings = await self._run_eslint(code, extension=".jsx", react_mode=True)
        if self._locate_eslint():
            tools.append("eslint-react")
        findings.extend(eslint_findings)

        # 2. Deterministic React security, performance, and hook rules
        custom_findings = self._analyze_react_patterns(code)
        existing = {(f.line, f.rule_id) for f in findings}
        for item in custom_findings:
            if (item.line, item.rule_id) not in existing:
                existing.add((item.line, item.rule_id))
                findings.append(item)

        tools.append("react-rule-engine")
        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="react",
            tool_used=", ".join(tools),
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    def _analyze_react_patterns(self, code: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if clean.startswith("//") or clean.startswith("/*"):
                continue

            # 1. dangerouslySetInnerHTML XSS vulnerability
            if "dangerouslySetInnerHTML" in clean:
                findings.append(
                    StaticFinding(
                        title="Unsafe dangerouslySetInnerHTML Usage (XSS Risk)",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="react/no-danger",
                        message="Rendering raw HTML via dangerouslySetInnerHTML exposes React components to Cross-Site Scripting (XSS).",
                        source_tool="react-rule-engine",
                        suggested_fix="Render sanitized text nodes directly or sanitize with DOMPurify.sanitize() before rendering.",
                    )
                )

            # 2. Index used as React list key
            if re.search(r"key=\{\s*(?:idx|index|i)\s*\}", clean):
                findings.append(
                    StaticFinding(
                        title="Array Index Used as React 'key' Prop",
                        category="performance",
                        severity="minor",
                        line=idx,
                        rule_id="react/no-array-index-key",
                        message="Using array index as key breaks reconciliation state stability when items are reordered, inserted, or deleted.",
                        source_tool="react-rule-engine",
                        suggested_fix="Use a stable unique identifier property such as key={item.id}.",
                    )
                )

            # 3. Direct array mutation inside component / state
            if re.search(r"\b(?:state|items|list|todos)\.(?:push|pop|splice|sort|reverse)\s*\(", clean):
                findings.append(
                    StaticFinding(
                        title="Potential Direct State Mutation in React",
                        category="bug",
                        severity="major",
                        line=idx,
                        rule_id="react/no-direct-mutation",
                        message="Mutating state arrays/objects in-place prevents React from detecting changes and causes stale UI renders.",
                        source_tool="react-rule-engine",
                        suggested_fix="Return a new copy using spread syntax ([...prev, item]) or immutable array helpers (.filter/.map).",
                    )
                )

            # 4. useEffect missing dependency array (infinite loop / excessive re-renders)
            if re.search(r"useEffect\s*\(\s*\([^)]*\)\s*=>\s*\{", clean):
                # Inspect nearby closing lines to see if a dependency array is omitted
                window = "\n".join(lines[idx - 1 : min(len(lines), idx + 14)])
                if re.search(r"set[A-Z]\w*\s*\(", window) and not re.search(r"\}\s*,\s*\[", window):
                    findings.append(
                        StaticFinding(
                            title="useEffect Without Dependency Array Triggering State Update",
                            category="performance",
                            severity="critical",
                            line=idx,
                            rule_id="react-hooks/missing-deps-array",
                            message="Calling setState inside a useEffect without a dependency array executes on every render, causing infinite render loops.",
                            source_tool="react-rule-engine",
                            suggested_fix="Pass an explicit dependency array (e.g., [] for mount-only or [dep]) as the second argument to useEffect.",
                        )
                    )

            # 5. Timer / listener inside useEffect without cleanup
            if re.search(r"\b(?:setInterval|addEventListener)\s*\(", clean):
                window = "\n".join(lines[max(0, idx - 5) : min(len(lines), idx + 10)])
                if "useEffect" in window and "return () =>" not in window and "clearInterval" not in window and "removeEventListener" not in window:
                    findings.append(
                        StaticFinding(
                            title="Missing Cleanup Function in useEffect Subscription/Timer",
                            category="performance",
                            severity="major",
                            line=idx,
                            rule_id="react-hooks/cleanup-leak",
                            message="Intervals or event listeners created in useEffect without a cleanup callback leak memory on unmount.",
                            source_tool="react-rule-engine",
                            suggested_fix="Return a cleanup function from useEffect calling clearInterval() or removeEventListener().",
                        )
                    )

            # 6. Conditional Hook Call
            if re.search(r"\bif\s*\([^)]*\)\s*(?:\{[^}]*)?\buse(?:State|Effect|Memo|Callback|Ref)\s*\(", clean):
                findings.append(
                    StaticFinding(
                        title="Conditional React Hook Invocation (Rules of Hooks Violation)",
                        category="bug",
                        severity="critical",
                        line=idx,
                        rule_id="react-hooks/rules-of-hooks",
                        message="Hooks must be called unconditionally at the top level of a React component to preserve hook call order.",
                        source_tool="react-rule-engine",
                        suggested_fix="Move the condition inside the hook or render branch after all hooks are declared.",
                    )
                )

        return findings
