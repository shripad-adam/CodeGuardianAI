"""Tests for the upgraded 8-project-type Advanced Code Review Engine, Complexity, Duplication, and Auto-Detection."""
import pytest
from app.services.static_analysis.analyzer_factory import AnalyzerFactory
from app.services.static_analysis.metrics_analyzer import MetricsAnalyzer
from app.services.static_analysis.project_detector import ProjectDetector


@pytest.mark.asyncio
async def test_all_eight_project_types_analyzers():
    # 1. Java
    java_code = """
    public class Auth {
        public boolean check(String pwd) {
            String secret = "hardcoded_jwt_secret_12345";
            if (pwd == "admin") return true;
            return false;
        }
    }
    """
    res_java = await AnalyzerFactory.get_analyzer("java").analyze(java_code)
    assert any(f.category == "security" for f in res_java.findings)
    assert any(f.rule_id == "string-compare-equals" for f in res_java.findings)

    # 2. Python (Ruff + Bandit + Pylint)
    py_code = """
import os
def run_cmd(user_input):
    return eval(user_input)
"""
    res_py = await AnalyzerFactory.get_analyzer("python").analyze(py_code)
    assert any(f.category == "security" for f in res_py.findings)

    # 3. JavaScript
    js_code = """
function greet(input) {
    var el = document.getElementById("msg");
    el.innerHTML = input;
    if (input == "x") eval(input);
}
"""
    res_js = await AnalyzerFactory.get_analyzer("javascript").analyze(js_code)
    assert any(f.category == "security" for f in res_js.findings)

    # 4. React.js
    react_code = """
import React, { useEffect, useState } from 'react';
export function UserList({ users }) {
    const [count, setCount] = useState(0);
    useEffect(() => {
        setCount(c => c + 1);
    });
    return (
        <div>
            {users.map((u, index) => (
                <div key={index} dangerouslySetInnerHTML={{ __html: u.bio }} />
            ))}
        </div>
    );
}
"""
    res_react = await AnalyzerFactory.get_analyzer("react").analyze(react_code)
    rules = [f.rule_id for f in res_react.findings]
    assert "react/no-danger" in rules
    assert "react-hooks/missing-deps-array" in rules or "react/no-array-index-key" in rules

    # 5. Node.js
    node_code = """
const express = require('express');
const fs = require('fs');
const { exec } = require('child_process');
const app = express();
app.get('/file', (req, res) => {
    const data = fs.readFileSync('/var/data/' + req.query.name);
    exec('ls ' + req.query.dir);
    res.send(req.query.name);
});
"""
    res_node = await AnalyzerFactory.get_analyzer("nodejs").analyze(node_code)
    node_rules = [f.rule_id for f in res_node.findings]
    assert "node/no-command-injection" in node_rules
    assert "node/path-traversal" in node_rules
    assert "node/no-sync" in node_rules

    # 6. C
    c_code = """
#include <stdio.h>
#include <stdlib.h>
void vuln(char *input) {
    char buf[32];
    gets(buf);
    printf(input);
    char *heap = (char *)malloc(64);
}
"""
    res_c = await AnalyzerFactory.get_analyzer("c").analyze(c_code)
    c_rules = [f.rule_id for f in res_c.findings]
    assert "c-unsafe-gets" in c_rules
    assert "c-format-string" in c_rules
    assert "c-memory-leak" in c_rules

    # 7. C++
    cpp_code = """
#include <iostream>
#include <cstring>
int main() {
    int* p = new int[10];
    int* q = NULL;
    char buf[16];
    strcpy(buf, "overflow");
    return 0;
}
"""
    res_cpp = await AnalyzerFactory.get_analyzer("cpp").analyze(cpp_code)
    cpp_rules = [f.rule_id for f in res_cpp.findings]
    assert "security-unsafe-strcpy" in cpp_rules
    assert "modernize-use-nullptr" in cpp_rules
    assert "cppcoreguidelines-owning-memory" in cpp_rules

    # 8. MERN Stack
    mern_code = """
const express = require('express');
const mongoose = require('mongoose');
const router = express.Router();
mongoose.connect('mongodb+srv://admin:SuperSecretPass@cluster0.mongodb.net/app');
router.post('/users/search', async (req, res) => {
    const users = await User.find(req.body);
    res.json(users);
});
"""
    res_mern = await AnalyzerFactory.get_analyzer("mern").analyze(mern_code)
    mern_rules = [f.rule_id for f in res_mern.findings]
    assert "mern/nosql-injection" in mern_rules
    assert "mern/hardcoded-mongo-uri" in mern_rules
    assert "mern/async-route-try-catch" in mern_rules


def test_project_detector_and_mern_detection():
    # Single-file auto-detection
    react_det = ProjectDetector.detect_snippet(
        "import { useState } from 'react'; export const App = () => <div />;",
        file_name="App.jsx",
        requested_language="auto",
    )
    assert react_det["project_type"] == "react"

    c_det = ProjectDetector.detect_snippet(
        "#include <stdio.h>\nint main() { printf(\"hi\"); return 0; }",
        file_name="main.c",
        requested_language="auto",
    )
    assert c_det["project_type"] == "c"

    # Multi-file MERN repository detection
    repo_det = ProjectDetector.detect_repository(
        file_paths=["client/package.json", "server/package.json", "client/src/App.jsx", "server/index.js"],
        manifest_contents={
            "client/package.json": '{"dependencies": {"react": "^18.2.0", "react-dom": "^18.2.0"}}',
            "server/package.json": '{"dependencies": {"express": "^4.18.2", "mongoose": "^8.0.0"}}',
        },
        sample_contents={},
    )
    assert repo_det["project_type"] == "mern"
    assert "React.js" in repo_det["detected_frameworks"]
    assert "Express.js" in repo_det["detected_frameworks"]
    assert "MongoDB/Mongoose" in repo_det["detected_frameworks"]


def test_cyclomatic_complexity_and_duplicate_detection():
    complex_py = """
def mega_branch(a, b, c, d, items):
    total = 0
    if a > 0 and b > 0 or c > 0:
        for item in items:
            if item > 10:
                total += 1
            elif item > 5:
                total += 2
            elif item > 2:
                total += 3
            else:
                while d > 0:
                    d -= 1
                    if d == 2:
                        break
    elif a < 0:
        if b < 0:
            total -= 1
    return total

def block_one(x):
    val1 = x * 2 + 10
    val2 = val1 - 5
    val3 = val2 * 3
    val4 = val3 + 100
    val5 = val4 / 2
    return val5

def block_two(x):
    val1 = x * 2 + 10
    val2 = val1 - 5
    val3 = val2 * 3
    val4 = val3 + 100
    val5 = val4 / 2
    return val5
"""
    metrics, findings = MetricsAnalyzer.analyze_code_metrics(complex_py, language="python", file_name="sample.py")
    assert metrics.max_cyclomatic_complexity > 10
    assert metrics.duplicate_blocks_count >= 1
    assert any(f.category == "complexity" for f in findings)
    assert any(f.category == "duplication" for f in findings)

    # Cross-file duplicates
    cross = MetricsAnalyzer.detect_cross_file_duplicates([
        ("a.js", "const step1 = a + 1;\nconst step2 = step1 * 2;\nconst step3 = step2 - 3;\nconst step4 = step3 + 4;\nconst step5 = step4 * 5;\nconst step6 = step5 / 6;"),
        ("b.js", "const step1 = a + 1;\nconst step2 = step1 * 2;\nconst step3 = step2 - 3;\nconst step4 = step3 + 4;\nconst step5 = step4 * 5;\nconst step6 = step5 / 6;"),
    ])
    assert cross["duplicate_blocks_count"] >= 1
    assert cross["duplication_percentage"] > 0


def test_auto_detect_end_to_end_review_pipeline(client):
    res = client.post("/api/v1/auth/register", json={
        "username": "autodev",
        "email": "autodev@example.com",
        "password": "Password123!",
    })
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "title": "React Auto Audit",
        "language": "auto",
        "file_name": "Widget.jsx",
        "code": """
import React, { useEffect, useState } from 'react';
export function Widget({ items, htmlContent }) {
    const [n, setN] = useState(0);
    useEffect(() => { setN(n + 1); });
    return <div dangerouslySetInnerHTML={{ __html: htmlContent }} />;
}
""",
    }
    resp = client.post("/api/v1/reviews", json=payload, headers=headers)
    assert resp.status_code == 201
    data = resp.json()
    assert data["project_type"] == "react"
    assert "metrics" in data
    assert "score_breakdown" in data and len(data["score_breakdown"]) == 5
    assert "recommendations" in data and len(data["recommendations"]) >= 1
    assert any(f.get("file_name") == "Widget.jsx" for f in data["findings"])
