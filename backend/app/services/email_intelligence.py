"""Structural, explainable phishing email intelligence (isolated research/shadow module).

STRICT PRINCIPLES:
- Missing authentication metadata (SPF/DKIM/DMARC) is represented as None (UNKNOWN),
  NEVER as an authentication failure.
- No individual heuristic is presented as conclusive malicious evidence.
- Zero raw email bodies, credentials, or sender PII are stored in explanations.
- Does NOT alter production PhishingAgent decisions or artifacts.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

_URL_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
_IP_HOST_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")
_HTML_RE = re.compile(r"<(?:html|body|div|p|br|table|a|img|script)\b|&nbsp;|href=", re.IGNORECASE)
_EMAIL_DOMAIN_RE = re.compile(r"@([a-z0-9.-]+\.[a-z]{2,})", re.IGNORECASE)

_URGENCY_TERMS = (
    "urgent", "immediately", "action required", "account suspended",
    "within 24 hours", "final notice", "verify immediately", "locked",
)
_CREDENTIAL_TERMS = (
    "password", "passcode", "credential", "login", "sign in",
    "verify your account", "confirm your identity", "reset your password",
)
_FINANCIAL_TERMS = (
    "wire transfer", "invoice", "bank account", "payment", "refund",
    "billing", "payroll", "gift card", "overdue",
)
_ATTACHMENT_TERMS = (
    "attached", "attachment", ".zip", ".exe", ".docm", ".xlsm", ".pdf",
)
_REDIRECT_TERMS = (
    "click here", "follow the link", "open the link", "visit this link",
    "redirect", "bit.ly", "tinyurl",
)


def normalize_email_text(text: str) -> str:
    """NFKC unicode normalization + whitespace collapse + lowercase."""
    if not isinstance(text, str):
        return ""
    norm = unicodedata.normalize("NFKC", text)
    return re.sub(r"\s+", " ", norm).strip().lower()


def _extract_domain(addr: Optional[str]) -> Optional[str]:
    if not addr or not isinstance(addr, str):
        return None
    m = _EMAIL_DOMAIN_RE.search(addr)
    return m.group(1).lower() if m else None


def _count_terms(text_lower: str, terms: tuple[str, ...]) -> int:
    return sum(1 for t in terms if t in text_lower)


@dataclass(frozen=True)
class StructuralEmailFeatures:
    url_count: int
    has_ip_url: int
    urgency_indicator_count: int
    credential_request_count: int
    financial_impersonation_count: int
    attachment_reference_count: int
    redirect_language_count: int
    html_markup_present: int
    text_length: int
    # Header-dependent signals: None when trustworthy header metadata is absent.
    sender_reply_to_mismatch: Optional[int] = None
    display_name_domain_mismatch: Optional[int] = None
    auth_failure_count: Optional[int] = None
    url_sender_domain_mismatch: Optional[int] = None

    def to_numeric_vector(self) -> List[float]:
        """9 deterministic text-only numeric features for TF-IDF hybrid experiments."""
        return [
            float(self.url_count),
            float(self.has_ip_url),
            float(self.urgency_indicator_count),
            float(self.credential_request_count),
            float(self.financial_impersonation_count),
            float(self.attachment_reference_count),
            float(self.redirect_language_count),
            float(self.html_markup_present),
            float(min(self.text_length, 20000)) / 20000.0,
        ]


STRUCTURAL_FEATURE_NAMES = [
    "url_count",
    "has_ip_url",
    "urgency_indicator_count",
    "credential_request_count",
    "financial_impersonation_count",
    "attachment_reference_count",
    "redirect_language_count",
    "html_markup_present",
    "text_length_norm",
]


@dataclass(frozen=True)
class EmailIntelligenceExplanation:
    features: StructuralEmailFeatures
    structural_indicators: List[str] = field(default_factory=list)
    authentication_status: str = "UNKNOWN_NOT_PROVIDED"
    missing_metadata: List[str] = field(default_factory=list)
    disclaimer: str = "Heuristic indicators are supporting evidence only, not conclusive proof."


def extract_structural_features(
    email_text: str,
    *,
    sender: Optional[str] = None,
    reply_to: Optional[str] = None,
    display_name: Optional[str] = None,
    auth_results: Optional[Dict[str, str]] = None,
) -> EmailIntelligenceExplanation:
    """Extract explainable structural features without treating missing metadata as failure."""
    raw = email_text if isinstance(email_text, str) else ""
    norm = normalize_email_text(raw)

    urls = _URL_RE.findall(raw)
    url_domains: List[str] = []
    has_ip_url = 0
    for u in urls:
        try:
            host = (urlparse(u).hostname or "").lower()
        except ValueError:
            host = ""
        if host:
            url_domains.append(host)
            if _IP_HOST_RE.match(host):
                has_ip_url = 1

    sender_dom = _extract_domain(sender)
    reply_dom = _extract_domain(reply_to)
    missing: List[str] = []

    if sender_dom and reply_dom:
        sender_reply_mismatch: Optional[int] = int(sender_dom != reply_dom)
    else:
        sender_reply_mismatch = None
        missing.append("sender_or_reply_to")

    if display_name and sender_dom:
        dn_dom = _extract_domain(display_name)
        display_mismatch: Optional[int] = int(bool(dn_dom and dn_dom != sender_dom))
    else:
        display_mismatch = None
        if not display_name:
            missing.append("display_name")

    if sender_dom and url_domains:
        url_dom_mismatch: Optional[int] = int(
            any(not (d == sender_dom or d.endswith("." + sender_dom)) for d in url_domains)
        )
    else:
        url_dom_mismatch = None

    if isinstance(auth_results, dict) and auth_results:
        fails = sum(
            1
            for k in ("spf", "dkim", "dmarc")
            if str(auth_results.get(k, "")).lower() in ("fail", "softfail", "permerror")
        )
        auth_fail_count: Optional[int] = fails
        auth_status = "AUTH_FAILURES_DETECTED" if fails > 0 else "AUTH_PASS_OR_NEUTRAL"
    else:
        auth_fail_count = None
        auth_status = "UNKNOWN_NOT_PROVIDED"
        missing.append("spf_dkim_dmarc")

    feats = StructuralEmailFeatures(
        url_count=len(urls),
        has_ip_url=has_ip_url,
        urgency_indicator_count=_count_terms(norm, _URGENCY_TERMS),
        credential_request_count=_count_terms(norm, _CREDENTIAL_TERMS),
        financial_impersonation_count=_count_terms(norm, _FINANCIAL_TERMS),
        attachment_reference_count=_count_terms(norm, _ATTACHMENT_TERMS),
        redirect_language_count=_count_terms(norm, _REDIRECT_TERMS),
        html_markup_present=int(bool(_HTML_RE.search(raw))),
        text_length=len(raw),
        sender_reply_to_mismatch=sender_reply_mismatch,
        display_name_domain_mismatch=display_mismatch,
        auth_failure_count=auth_fail_count,
        url_sender_domain_mismatch=url_dom_mismatch,
    )

    indicators: List[str] = []
    if feats.has_ip_url:
        indicators.append("ip_literal_url")
    if feats.sender_reply_to_mismatch == 1:
        indicators.append("sender_reply_to_domain_mismatch")
    if feats.display_name_domain_mismatch == 1:
        indicators.append("display_name_domain_mismatch")
    if feats.url_sender_domain_mismatch == 1:
        indicators.append("url_sender_domain_mismatch")
    if feats.auth_failure_count and feats.auth_failure_count > 0:
        indicators.append(f"auth_failures:{feats.auth_failure_count}")
    if feats.urgency_indicator_count > 0:
        indicators.append(f"urgency_terms:{feats.urgency_indicator_count}")
    if feats.credential_request_count > 0:
        indicators.append(f"credential_terms:{feats.credential_request_count}")
    if feats.financial_impersonation_count > 0:
        indicators.append(f"financial_terms:{feats.financial_impersonation_count}")
    if feats.attachment_reference_count > 0:
        indicators.append(f"attachment_refs:{feats.attachment_reference_count}")
    if feats.redirect_language_count > 0:
        indicators.append(f"redirect_language:{feats.redirect_language_count}")
    if feats.html_markup_present:
        indicators.append("html_markup_present")

    return EmailIntelligenceExplanation(
        features=feats,
        structural_indicators=indicators,
        authentication_status=auth_status,
        missing_metadata=missing,
    )
