"""Genuine structural & lexical feature engineering for email datasets.

Does NOT fabricate missing email headers (SPF/DKIM/DMARC/Reply-To/Return-Path).
"""
from __future__ import annotations

import re
from typing import Dict, List

_URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)
_HTML_RE = re.compile(r"<(html|body|table|div|a\s+href|script|img|br|p)[\s>]", re.IGNORECASE)
_URGENCY_RE = re.compile(
    r"\b(urgent|immediately|action required|verify now|suspend(?:ed)?|expire[sd]?|final notice|last chance|act now)\b",
    re.IGNORECASE,
)
_CRED_PAY_RE = re.compile(
    r"\b(password|login|sign\s*in|account|bank|credit card|wire transfer|invoice|payment|social security|ssn|credential)\b",
    re.IGNORECASE,
)

EMAIL_FEATURE_COLUMNS: List[str] = [
    "subject_length",
    "body_length",
    "url_count",
    "has_html",
    "urgency_keyword_count",
    "credential_payment_keyword_count",
    "exclamation_count",
    "uppercase_ratio",
    "digit_count",
]


def extract_email_features(subject: str, body: str) -> Dict[str, float]:
    subj = str(subject or "")
    bd = str(body or "")
    combined = f"{subj}\n{bd}"
    n_alpha = sum(ch.isalpha() for ch in combined)
    n_upper = sum(ch.isupper() for ch in combined)
    urls = _URL_RE.findall(combined)
    return {
        "subject_length": len(subj),
        "body_length": len(bd),
        "url_count": len(urls),
        "has_html": 1 if _HTML_RE.search(bd) else 0,
        "urgency_keyword_count": len(_URGENCY_RE.findall(combined)),
        "credential_payment_keyword_count": len(_CRED_PAY_RE.findall(combined)),
        "exclamation_count": combined.count("!"),
        "uppercase_ratio": round(n_upper / n_alpha, 6) if n_alpha > 0 else 0.0,
        "digit_count": sum(ch.isdigit() for ch in combined),
    }
