"""
HTTP Detection Module
Provides deterministic, rule-based detection for SQL Injection (SQLi) and Cross-Site Scripting (XSS).
"""
import re
import urllib.parse
import html
import logging
from typing import Dict, Any, List

logger = logging.getLogger("Cyberai.HTTPDetector")

class HTTPDetector:
    """
    Deterministic rule-based detector for HTTP application-layer attacks.
    """
    
    # Sensitive headers to redact
    SENSITIVE_HEADERS = {'authorization', 'cookie', 'set-cookie', 'x-api-key', 'session'}
    MAX_BODY_INSPECTION_SIZE = 10240  # 10 KB limit for regex scanning

    def __init__(self):
        # SQLi Patterns
        self.sqli_patterns = [
            (re.compile(r'(?i)\bUNION\b\s+(?:ALL\s+)?\bSELECT\b'), "UNION SELECT pattern"),
            (re.compile(r'(?i)\b(?:OR|AND)\b\s+[\'"]?\w+[\'"]?\s*(?:=|LIKE|>|<)\s*[\'"]?\w+[\'"]?'), "Boolean inference (OR/AND logic)"),
            (re.compile(r'(?i)\b(?:OR|AND)\b\s+\d+\s*=\s*\d+'), "Boolean inference (numeric)"),
            (re.compile(r'(?i);\s*\b(?:DROP|INSERT|UPDATE|DELETE|ALTER|TRUNCATE|EXEC)\b'), "Stacked query execution"),
            (re.compile(r'--\s*$|/\*.*?\*/|;--'), "SQL comment injection"),
            (re.compile(r'(?i)\b(?:SELECT|UPDATE|INSERT)\b.*\b(?:FROM|INTO|SET)\b.*(?:\'|"|;)'), "Suspicious SQL statement with quotes"),
            (re.compile(r'(?i)\bEXEC\b\s*\(\s*@'), "Dynamic SQL execution (EXEC)"),
            (re.compile(r'(?i)\bWAITFOR\b\s+\bDELAY\b'), "Time-based SQL injection")
        ]

        # XSS Patterns
        self.xss_patterns = [
            (re.compile(r'(?i)<\s*script[^>]*>(.*?)<\s*/\s*script\s*>'), "Script tag injection"),
            (re.compile(r'(?i)<\s*script[^>]*>'), "Open script tag"),
            (re.compile(r'(?i)\bjavascript\s*:'), "javascript: URI scheme"),
            (re.compile(r'(?i)\bon(?:load|error|mouseover|click|focus|blur|change|submit)\s*=\s*[\'"]?[^\'"]+'), "Inline event handler injection"),
            (re.compile(r'(?i)<\s*(?:iframe|object|embed|applet|svg|body|html)\b[^>]*\bon\w+\s*='), "Active HTML element with event handler")
        ]

    def _sanitize_headers(self, headers: Dict[str, str]) -> Dict[str, str]:
        """Redacts sensitive header values."""
        if not headers:
            return {}
        sanitized = {}
        for k, v in headers.items():
            if k.lower() in self.SENSITIVE_HEADERS:
                sanitized[k] = "[REDACTED]"
            else:
                sanitized[k] = v
        return sanitized

    def _normalize(self, payload: str) -> str:
        """
        Safely normalizes input for detection:
        - URL decoding
        - HTML decoding
        - Truncates to avoid DoS on massive payloads
        """
        if not payload:
            return ""
        # Bound length before regex to prevent ReDoS
        if len(payload) > self.MAX_BODY_INSPECTION_SIZE:
            payload = payload[:self.MAX_BODY_INSPECTION_SIZE]
            
        decoded_url = urllib.parse.unquote_plus(payload)
        decoded_html = html.unescape(decoded_url)
        return decoded_html

    def _inspect_payload(self, text: str, location: str, findings: List[Dict[str, Any]]):
        """Runs SQLi and XSS rules against a specific string."""
        if not text:
            return

        normalized_text = self._normalize(text)
        
        # Check SQLi
        for pattern, description in self.sqli_patterns:
            if pattern.search(normalized_text):
                findings.append({
                    "attack_type": "SQL_INJECTION",
                    "pattern": description,
                    "location": location
                })
                
        # Check XSS
        for pattern, description in self.xss_patterns:
            if pattern.search(normalized_text):
                findings.append({
                    "attack_type": "XSS",
                    "pattern": description,
                    "location": location
                })

    def analyze(self, http_event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyzes an HTTP event dict for SQLi and XSS.
        Returns a ThreatAnalysis-compatible result dictionary.
        """
        findings = []
        
        # Extract fields
        url = http_event.get('url', '')
        path = http_event.get('path', '')
        query = http_event.get('query', '')
        body = http_event.get('body', '')
        headers = http_event.get('headers', {})
        
        # Sanitize headers for evidence, but we can inspect non-sensitive headers
        sanitized_headers = self._sanitize_headers(headers)
        
        # Inspect locations
        self._inspect_payload(url, "url", findings)
        self._inspect_payload(path, "path", findings)
        self._inspect_payload(query, "query_parameter", findings)
        self._inspect_payload(body, "body", findings)
        
        # Inspect non-redacted headers (e.g., User-Agent)
        for k, v in sanitized_headers.items():
            if v != "[REDACTED]":
                self._inspect_payload(v, f"header_{k}", findings)

        if not findings:
            return {
                "threat_score": 0.0,
                "status": "CLEAN",
                "confidence": 0.5,
                "explanation": "No suspicious HTTP patterns detected."
            }

        # Aggregate findings
        sqli_findings = [f for f in findings if f["attack_type"] == "SQL_INJECTION"]
        xss_findings = [f for f in findings if f["attack_type"] == "XSS"]
        
        # Determine threat score and confidence based on finding strength
        threat_score = 0.0
        attack_types = []
        evidence_list = []
        
        if sqli_findings:
            attack_types.append("SQL_INJECTION")
            threat = min(0.95, 0.60 + (len(sqli_findings) * 0.15))
            threat_score = max(threat_score, threat)
            evidence_list.extend([f["pattern"] for f in sqli_findings])
            
        if xss_findings:
            attack_types.append("XSS")
            threat = min(0.90, 0.55 + (len(xss_findings) * 0.15))
            threat_score = max(threat_score, threat)
            evidence_list.extend([f["pattern"] for f in xss_findings])

        confidence = min(0.98, 0.60 + (len(findings) * 0.10))
        
        primary_attack = attack_types[0] if attack_types else "HTTP_ATTACK"
        
        return {
            "threat_score": threat_score,
            "status": "MALICIOUS",
            "confidence": confidence,
            "explanation": f"Detected {len(findings)} HTTP threat indicators across {len(attack_types)} categories.",
            "evidence": {
                "attack_type": primary_attack,
                "all_attack_types": attack_types,
                "indicators": list(set(evidence_list)),
                "locations": list(set([f["location"] for f in findings])),
                "source_ip": http_event.get('source_ip')
            }
        }
