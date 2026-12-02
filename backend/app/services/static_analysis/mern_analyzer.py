"""Composite MERN Stack (MongoDB, Express.js, React.js, Node.js) static analyzer."""
import re
import time
from typing import List

from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
)
from app.services.static_analysis.node_analyzer import NodeAnalyzer
from app.services.static_analysis.react_analyzer import ReactAnalyzer


class MernAnalyzer(BaseStaticAnalyzer):
    """
    Full-stack analyzer for MERN applications combining:
    - React.js & Hooks diagnostics (frontend JSX/TSX)
    - Node.js & Express security/performance diagnostics (backend API)
    - MongoDB / Mongoose NoSQL injection, schema, and query optimization rules
    """

    def __init__(self):
        self.node_analyzer = NodeAnalyzer()
        self.react_analyzer = ReactAnalyzer()

    def is_available(self) -> bool:
        return True

    async def analyze(self, code: str) -> StaticAnalysisResult:
        start_time = time.time()
        findings: List[StaticFinding] = []
        tools: List[str] = []

        is_react_like = bool(
            re.search(r"""from\s+['"]react['"]|useState|useEffect|return\s*\(\s*<""", code)
        )
        is_node_like = bool(
            re.search(r"""express|mongoose|MongoClient|app\.(?:get|post|put|delete|use)|req\.|res\.""", code)
        )

        if is_react_like and not is_node_like:
            res = await self.react_analyzer.analyze(code)
            findings.extend(res.findings)
            tools.append(res.tool_used)
        elif is_node_like and not is_react_like:
            res = await self.node_analyzer.analyze(code)
            findings.extend(res.findings)
            tools.append(res.tool_used)
        else:
            # Mixed or generic JS/MERN snippet: run Node rules + React pattern rules
            node_res = await self.node_analyzer.analyze(code)
            findings.extend(node_res.findings)
            tools.append(node_res.tool_used)
            if is_react_like:
                react_patterns = self.react_analyzer._analyze_react_patterns(code)
                findings.extend(react_patterns)
                tools.append("react-rule-engine")

        # Always run MERN/MongoDB-specific rules
        mern_findings = self._analyze_mongodb_and_mern_rules(code)
        seen = {(f.line, f.rule_id) for f in findings}
        for mf in mern_findings:
            if (mf.line, mf.rule_id) not in seen:
                seen.add((mf.line, mf.rule_id))
                findings.append(mf)

        tools.append("mern-mongo-engine")
        elapsed = int((time.time() - start_time) * 1000)
        return StaticAnalysisResult(
            language="mern",
            tool_used=", ".join(dict.fromkeys(tools)),
            success=True,
            findings=findings,
            execution_time_ms=elapsed,
        )

    def _analyze_mongodb_and_mern_rules(self, code: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if clean.startswith("//") or clean.startswith("/*"):
                continue

            # 1. NoSQL Operator Injection (passing raw req.body or req.query to Mongoose/Mongo find)
            if re.search(r"\.(?:find|findOne|findOneAndUpdate|deleteMany|updateOne)\s*\(\s*req\.(?:body|query)", clean):
                findings.append(
                    StaticFinding(
                        title="NoSQL Injection Risk: Raw req.body/req.query Passed to MongoDB Query",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="mern/nosql-injection",
                        message="Passing unvalidated req.body or req.query directly into MongoDB queries allows attackers to inject '$ne', '$gt', or '$regex' operators.",
                        source_tool="mern-mongo-engine",
                        suggested_fix="Explicitly extract & cast expected primitive fields (e.g., String(req.body.email)) or validate with Zod/Joi and use express-mongo-sanitize.",
                    )
                )

            # 2. Dangerous $where operator in MongoDB queries
            if "$where" in clean:
                findings.append(
                    StaticFinding(
                        title="Unsafe MongoDB '$where' Operator Execution",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="mern/no-mongo-where",
                        message="MongoDB '$where' evaluates JavaScript expressions on the database server, risking injection and severe query performance degradation.",
                        source_tool="mern-mongo-engine",
                        suggested_fix="Replace '$where' with standard MongoDB query operators or aggregation expressions.",
                    )
                )

            # 3. Hardcoded MongoDB Atlas/Connection URI with credentials
            if re.search(r"mongodb(?:\+srv)?://[^:\s]+:[^@\s]+@", clean):
                findings.append(
                    StaticFinding(
                        title="Hardcoded MongoDB Connection String with Credentials",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="mern/hardcoded-mongo-uri",
                        message="Embedding MongoDB username and password directly in source code leaks database credentials.",
                        source_tool="mern-mongo-engine",
                        suggested_fix="Load the connection URI via `process.env.MONGODB_URI`.",
                    )
                )

            # 4. Mongoose read query without .lean()
            if re.search(r"\.(?:find|findById|findOne)\([^)]*\)\s*(?:\.limit|\s*;|\s*$)", clean) and ".lean(" not in code and "await " in clean:
                findings.append(
                    StaticFinding(
                        title="Mongoose Query Missing .lean() Optimization",
                        category="performance",
                        severity="info",
                        line=idx,
                        rule_id="mern/mongoose-use-lean",
                        message="Mongoose returns heavy hydrated Document instances by default; read-only API endpoints run significantly faster with .lean().",
                        source_tool="mern-mongo-engine",
                        suggested_fix="Chain `.lean()` onto read-only Mongoose queries.",
                    )
                )

            # 5. Unhandled async Express route without try/catch
            if re.search(r"(?:app|router)\.(?:get|post|put|patch|delete)\s*\([^,]+,\s*async\s*\(", clean):
                window = "\n".join(lines[idx - 1 : min(len(lines), idx + 15)])
                if "try" not in window and "next(" not in window:
                    findings.append(
                        StaticFinding(
                            title="Async Express Route Handler Missing Error Handling",
                            category="bug",
                            severity="major",
                            line=idx,
                            rule_id="mern/async-route-try-catch",
                            message="Async Express 4 route handlers without try/catch or error-forwarding wrappers can hang requests or crash on rejected promises.",
                            source_tool="mern-mongo-engine",
                            suggested_fix="Wrap async logic in try/catch and pass errors to `next(err)`, or use an express-async-handler wrapper.",
                        )
                    )

        return findings
