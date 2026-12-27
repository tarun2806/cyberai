import pytest
from app.core.http_detection import HTTPDetector

@pytest.fixture
def detector():
    return HTTPDetector()

# ---------------------------------------------------------------------------
# SQL INJECTION TESTS
# ---------------------------------------------------------------------------

def test_sqli_union_select(detector):
    """Detects UNION SELECT pattern."""
    event = {
        "url": "http://example.com/api/users?id=1 UNION ALL SELECT username, password FROM users",
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "SQL_INJECTION"
    assert "UNION SELECT pattern" in result["evidence"]["indicators"]
    assert "url" in result["evidence"]["locations"]

def test_sqli_boolean_inference(detector):
    """Detects OR 1=1 boolean inference."""
    event = {
        "query": "id=1' OR '1'='1",
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "SQL_INJECTION"
    assert "Boolean inference (OR/AND logic)" in result["evidence"]["indicators"]

def test_sqli_stacked_query(detector):
    """Detects stacked query (;) execution."""
    event = {
        "body": '{"username": "admin\'; DROP TABLE users;--"}',
        "method": "POST"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "SQL_INJECTION"
    assert "Stacked query execution" in result["evidence"]["indicators"]

def test_sqli_encoded(detector):
    """Detects URL-encoded SQLi."""
    event = {
        "query": "q=1%27%20UNION%20SELECT%20password%20FROM%20admins--",
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "SQL_INJECTION"
    assert "UNION SELECT pattern" in result["evidence"]["indicators"]

def test_sqli_false_positive_normal_search(detector):
    """Normal search query with SQL-like words should be CLEAN."""
    event = {
        "query": "q=union+bank+select+checking",
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "CLEAN"

# ---------------------------------------------------------------------------
# XSS TESTS
# ---------------------------------------------------------------------------

def test_xss_script_tag(detector):
    """Detects <script> tag injection."""
    event = {
        "query": "search=<script>alert('XSS')</script>",
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "XSS"
    assert "Script tag injection" in result["evidence"]["indicators"]

def test_xss_javascript_uri(detector):
    """Detects javascript: URI injection."""
    event = {
        "body": '{"profile_link": "javascript:eval(atob(\'YWxlcnQoMSk=\'))"}',
        "method": "POST"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "XSS"
    assert "javascript: URI scheme" in result["evidence"]["indicators"]

def test_xss_event_handler(detector):
    """Detects inline event handler (onerror=)."""
    event = {
        "path": "/image/<img src=x onerror=alert(1)>",
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "XSS"
    assert "Inline event handler injection" in result["evidence"]["indicators"]

def test_xss_encoded(detector):
    """Detects HTML/URL-encoded XSS."""
    event = {
        "query": "name=%3Cscript%3Ealert%281%29%3C%2Fscript%3E",
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["attack_type"] == "XSS"
    assert "Script tag injection" in result["evidence"]["indicators"]

def test_xss_false_positive_documentation(detector):
    """Normal text mentioning scripts or javascript should be CLEAN."""
    event = {
        "body": "To include a script, use the html script element.",
        "method": "POST"
    }
    result = detector.analyze(event)
    assert result["status"] == "CLEAN"

# ---------------------------------------------------------------------------
# COMBINED & SECURITY TESTS
# ---------------------------------------------------------------------------

def test_combined_sqli_and_xss(detector):
    """Detects both SQLi and XSS in the same request."""
    event = {
        "query": "id=1' OR 1=1--",
        "body": "<script>alert(1)</script>",
        "method": "POST"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    
    attack_types = result["evidence"]["all_attack_types"]
    assert "SQL_INJECTION" in attack_types
    assert "XSS" in attack_types
    assert result["threat_score"] > 0.8  # high confidence/score

def test_sanitization_redacts_sensitive_headers(detector):
    """Ensures Authorization and Cookie headers are redacted before inspection."""
    event = {
        "headers": {
            "Authorization": "Bearer super_secret_token_123 UNION SELECT",
            "Cookie": "session_id=abc123script",
            "User-Agent": "Mozilla/5.0 <script>alert(1)</script>"
        },
        "method": "GET"
    }
    result = detector.analyze(event)
    assert result["status"] == "MALICIOUS"
    
    # Should flag User-Agent
    assert "header_User-Agent" in result["evidence"]["locations"]
    # Should NOT flag Authorization or Cookie because they were redacted
    assert "header_Authorization" not in result["evidence"]["locations"]
    assert "header_Cookie" not in result["evidence"]["locations"]

def test_body_size_limit(detector):
    """Ensures huge bodies are truncated to avoid ReDoS."""
    # 20KB of 'A's + an XSS payload at the very end
    large_body = ("A" * 20000) + "<script>alert(1)</script>"
    event = {
        "body": large_body,
        "method": "POST"
    }
    result = detector.analyze(event)
    # The XSS payload was truncated out, so it should be CLEAN
    assert result["status"] == "CLEAN"

def test_empty_request_is_clean(detector):
    """Empty request should not crash and return CLEAN."""
    event = {}
    result = detector.analyze(event)
    assert result["status"] == "CLEAN"
