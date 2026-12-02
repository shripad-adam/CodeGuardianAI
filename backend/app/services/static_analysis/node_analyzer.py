"""Deterministic Node.js & Express static analyzer."""
import re
import time
from typing import List

from app.services.static_analysis.base_analyzer import (
    BaseStaticAnalyzer,
    StaticAnalysisResult,
    StaticFinding,
)
from app.services.static_analysis.js_analyzer import JavaScriptAnalyzer


class NodeAnalyzer(JavaScriptAnalyzer):
    """Analyzes Node.js / Express backend code for command injection, path traversal, sync I/O, and middleware security."""

    async def analyze(self, code: str) -> StaticAnalysisResult:
        base_result = await super().analyze(code)
        start_extra = time.time()
        findings = list(base_result.findings)

        node_findings = self._analyze_node_patterns(code)
        self._dedup_append(findings, node_findings)

        extra_ms = int((time.time() - start_extra) * 1000)
        return StaticAnalysisResult(
            language="nodejs",
            tool_used=f"{base_result.tool_used}, nodejs-rule-engine",
            success=base_result.success,
            findings=findings,
            execution_time_ms=base_result.execution_time_ms + extra_ms,
        )

    def _analyze_node_patterns(self, code: str) -> List[StaticFinding]:
        findings: List[StaticFinding] = []
        lines = code.split("\n")

        for idx, line in enumerate(lines, 1):
            clean = line.strip()
            if clean.startswith("//") or clean.startswith("/*"):
                continue

            # 1. OS Command Injection via child_process.exec / execSync
            if re.search(r"\b(?:exec|execSync)\s*\(", clean) and (
                "req." in clean or "${" in clean or "+" in clean
            ):
                findings.append(
                    StaticFinding(
                        title="Potential OS Command Injection in child_process",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="node/no-command-injection",
                        message="Executing shell commands constructed from dynamic/request input allows arbitrary OS command execution (CWE-78).",
                        source_tool="nodejs-rule-engine",
                        suggested_fix="Use execFile() or spawn() with explicit argument arrays and shell: false.",
                    )
                )

            # 2. Path Traversal in fs calls
            if re.search(r"\b(?:fs\.|readFile|writeFile|createReadStream|path\.join)\b", clean) and (
                "req." in clean
            ):
                findings.append(
                    StaticFinding(
                        title="Unvalidated Request Input in File Path Operation (Path Traversal)",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="node/path-traversal",
                        message="Directly passing req.params/req.query/req.body into file operations allows attackers to traverse directories via '../'.",
                        source_tool="nodejs-rule-engine",
                        suggested_fix="Resolve paths with path.resolve() and verify the result starts with the intended base directory.",
                    )
                )

            # 3. Blocking Synchronous I/O in Node.js server
            if re.search(r"\b(?:readFileSync|writeFileSync|existsSync|readdirSync|pbkdf2Sync)\s*\(", clean):
                findings.append(
                    StaticFinding(
                        title="Blocking Synchronous I/O on Node.js Event Loop",
                        category="performance",
                        severity="major",
                        line=idx,
                        rule_id="node/no-sync",
                        message="Synchronous fs/crypto calls block the single-threaded Node.js event loop, degrading concurrency under load.",
                        source_tool="nodejs-rule-engine",
                        suggested_fix="Use async promise APIs (fs.promises.readFile, async crypto) instead of *Sync methods.",
                    )
                )

            # 4. Overly permissive CORS configuration
            if re.search(r"cors\s*\(\s*\)|origin\s*:\s*['\"]\*['\"]", clean):
                findings.append(
                    StaticFinding(
                        title="Wildcard / Unrestricted CORS Policy",
                        category="security",
                        severity="major",
                        line=idx,
                        rule_id="express/restricted-cors",
                        message="Permitting any origin ('*') can expose API endpoints to unauthorized cross-origin requests.",
                        source_tool="nodejs-rule-engine",
                        suggested_fix="Configure an explicit origin allowlist via environment variables.",
                    )
                )

            # 5. Reflected XSS via res.send with request data
            if re.search(r"res\.(?:send|write)\s*\(.*req\.(?:query|params|body)", clean):
                findings.append(
                    StaticFinding(
                        title="Potential Reflected XSS in Express Response",
                        category="security",
                        severity="critical",
                        line=idx,
                        rule_id="express/no-reflected-xss",
                        message="Sending unescaped request parameters directly via res.send() can execute malicious scripts in clients.",
                        source_tool="nodejs-rule-engine",
                        suggested_fix="Return structured JSON via res.json() or sanitize/escape HTML output.",
                    )
                )

        # 6. Check Express app missing helmet() security headers
        if ("express()" in code or "require('express')" in code or 'from "express"' in code) and "helmet" not in code:
            findings.append(
                StaticFinding(
                    title="Missing Express Security Headers Middleware (helmet)",
                    category="security",
                    severity="minor",
                    line=1,
                    rule_id="express/use-helmet",
                    message="Express application does not appear to configure 'helmet' HTTP security headers (CSP, HSTS, X-Frame-Options).",
                    source_tool="nodejs-rule-engine",
                    suggested_fix="Install and register `app.use(helmet())` early in the Express middleware chain.",
                )
            )

        return findings
