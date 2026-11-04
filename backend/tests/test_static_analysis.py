"""Unit and integration tests for multi-language static code analysis subsystem."""
import pytest
from app.core.exceptions import ValidationException
from app.services.static_analysis.analyzer_factory import AnalyzerFactory


@pytest.mark.asyncio
async def test_python_syntax_error():
    analyzer = AnalyzerFactory.get_analyzer("python")
    code = "def invalid_func(\n    x = 10"  # Missing closing paren & body
    result = await analyzer.analyze(code)

    assert result.success is True
    assert len(result.findings) >= 1
    syntax_findings = [f for f in result.findings if f.category == "syntax"]
    assert len(syntax_findings) >= 1
    assert syntax_findings[0].severity == "critical"
    assert syntax_findings[0].line is not None


@pytest.mark.asyncio
async def test_python_ruff_linter_and_ast():
    analyzer = AnalyzerFactory.get_analyzer("python")
    code = """import os
import sys

def compute():
    unused_var = 42
    try:
        val = eval("2 + 2")
    except:
        pass
    return 10
"""
    result = await analyzer.analyze(code)
    assert result.success is True
    assert len(result.findings) >= 2

    # Check for security finding (eval)
    eval_findings = [f for f in result.findings if "eval" in f.title.lower()]
    assert len(eval_findings) >= 1
    assert eval_findings[0].category == "security"

    # Check for unused import or variable
    maintainability_findings = [f for f in result.findings if f.category == "maintainability"]
    assert len(maintainability_findings) >= 1


@pytest.mark.asyncio
async def test_javascript_syntax_and_rules():
    analyzer = AnalyzerFactory.get_analyzer("javascript")
    
    # 1. Syntax check
    bad_syntax = "function test() { let a = ; }"
    res_syntax = await analyzer.analyze(bad_syntax)
    assert any(f.category == "syntax" for f in res_syntax.findings)

    # 2. Pattern checks: eval, innerHTML, loose equality
    dirty_js = """
    function render(userInput) {
        var el = document.getElementById("target");
        el.innerHTML = userInput;
        if (userInput == "admin") {
            eval(userInput);
        }
    }
    """
    res_rules = await analyzer.analyze(dirty_js)
    sec_findings = [f for f in res_rules.findings if f.category == "security"]
    assert len(sec_findings) >= 2  # innerHTML + eval
    assert any("innerhtml" in f.title.lower() for f in sec_findings)
    assert any("eval" in f.title.lower() for f in sec_findings)


@pytest.mark.asyncio
async def test_java_analyzer_rules():
    analyzer = AnalyzerFactory.get_analyzer("java")

    # 1. Unclosed bracket
    bad_bracket = """
    public class Example {
        public void run() {
            System.out.println("Missing closing brace");
    }
    """
    res_bracket = await analyzer.analyze(bad_bracket)
    assert any(f.category == "syntax" for f in res_bracket.findings)

    # 2. String comparison using == and empty catch
    dirty_java = """
    public class Auth {
        public boolean verify(String token) {
            String secretKey = "super_secret_jwt_key_12345";
            try {
                if (token == "secret") {
                    return true;
                }
            } catch (Exception e) {}
            return false;
        }
    }
    """
    res_rules = await analyzer.analyze(dirty_java)
    rule_ids = [f.rule_id for f in res_rules.findings]
    assert "string-compare-equals" in rule_ids
    assert "empty-catch-block" in rule_ids
    assert "hardcoded-secret" in rule_ids


@pytest.mark.asyncio
async def test_cpp_analyzer_rules():
    analyzer = AnalyzerFactory.get_analyzer("cpp")

    # 1. Unmatched delimiter
    bad_cpp = "int main() { return 0; ]"
    res_delim = await analyzer.analyze(bad_cpp)
    assert any(f.category == "syntax" for f in res_delim.findings)

    # 2. Memory security issues: gets, strcpy, NULL
    unsafe_cpp = """
    #include <iostream>
    #include <cstring>

    int main() {
        char buffer[64];
        gets(buffer);
        strcpy(buffer, "test");
        int* ptr = NULL;
        return 0;
    }
    """
    res_unsafe = await analyzer.analyze(unsafe_cpp)
    rule_ids = [f.rule_id for f in res_unsafe.findings]
    assert "security-unsafe-gets" in rule_ids
    assert "security-unsafe-strcpy" in rule_ids
    assert "modernize-use-nullptr" in rule_ids


def test_analyzer_factory_aliases_and_errors():
    assert AnalyzerFactory.get_analyzer("py").__class__.__name__ == "PythonAnalyzer"
    assert AnalyzerFactory.get_analyzer("js").__class__.__name__ == "JavaScriptAnalyzer"
    assert AnalyzerFactory.get_analyzer("ts").__class__.__name__ == "JavaScriptAnalyzer"
    assert AnalyzerFactory.get_analyzer("c++").__class__.__name__ == "CppAnalyzer"
    assert AnalyzerFactory.get_analyzer("java").__class__.__name__ == "JavaAnalyzer"

    with pytest.raises(ValidationException):
        AnalyzerFactory.get_analyzer("ruby_unknown_lang")
