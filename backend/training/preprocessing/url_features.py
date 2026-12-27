"""Lexical and structural feature engineering for raw phishing URLs.

No live network/DNS/WHOIS/reputation lookups are performed so features remain
fully reproducible and free of temporal lookahead leakage.
"""
from __future__ import annotations

import ipaddress
import math
import re
from collections import Counter
from typing import Dict, List
from urllib.parse import parse_qs, urlsplit

SHORTENER_DOMAINS = {
    "bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly", "is.gd", "buff.ly",
    "adf.ly", "bl.ink", "lnkd.in", "rebrand.ly", "rb.gy", "shorturl.at",
    "cutt.ly", "tiny.cc", "cli.gs", "tr.im", "v.gd", "x.co",
}

SUSPICIOUS_EXTENSIONS = {
    ".exe", ".zip", ".rar", ".7z", ".apk", ".scr", ".bat", ".cmd",
    ".ps1", ".vbs", ".js", ".jar", ".msi", ".dll", ".php",
}

URL_FEATURE_COLUMNS: List[str] = [
    # Core 8 canonical CyberAI production features
    "url_length",
    "digit_count",
    "special_count",
    "has_at",
    "has_dash",
    "has_dot",
    "has_double_slash",
    "entropy",
    # Extended lexical & structural features (v3 candidate contract)
    "hostname_length",
    "path_length",
    "query_length",
    "subdomain_count",
    "dot_count",
    "hyphen_count",
    "is_ip_host",
    "is_https",
    "is_punycode",
    "is_shortener",
    "query_param_count",
    "has_suspicious_ext",
    "encoded_char_ratio",
    "path_depth",
    "tld_length",
    "digit_ratio",
]

_PCT_ENCODED_RE = re.compile(r"%[0-9a-fA-F]{2}")


def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def normalize_url(url: str) -> str:
    s = str(url).strip().lower()
    if s.endswith("/"):
        s = s[:-1]
    return s


def extract_host(url: str) -> str:
    s = str(url).strip().lower()
    try:
        sp = urlsplit(s if "://" in s else "http://" + s)
        host = sp.hostname or ""
    except Exception:
        s2 = s.split("://", 1)[-1]
        host = s2.split("/", 1)[0].split("?", 1)[0].split(":", 1)[0]
    if host.startswith("www."):
        host = host[4:]
    return host


def _is_ip(host: str) -> int:
    if not host:
        return 0
    try:
        ipaddress.ip_address(host.strip("[]"))
        return 1
    except ValueError:
        return 0


def extract_url_features(url: str) -> Dict[str, float]:
    raw = str(url).strip()
    n = len(raw)
    try:
        sp = urlsplit(raw if "://" in raw else "http://" + raw)
        scheme = sp.scheme.lower()
        host = (sp.hostname or "").lower()
        path = sp.path or ""
        query = sp.query or ""
    except Exception:
        scheme, host, path, query = "", "", "", ""

    host_nowww = host[4:] if host.startswith("www.") else host
    labels = [p for p in host_nowww.split(".") if p]
    subdomain_count = max(0, len(labels) - 2) if len(labels) >= 2 and not _is_ip(host_nowww) else 0
    tld_len = len(labels[-1]) if labels and not _is_ip(host_nowww) else 0
    digit_count = sum(ch.isdigit() for ch in raw)
    pct_hits = len(_PCT_ENCODED_RE.findall(raw))
    path_segs = [p for p in path.split("/") if p]
    ext_match = 0
    if path_segs:
        last = path_segs[-1].lower()
        if any(last.endswith(ext) for ext in SUSPICIOUS_EXTENSIONS):
            ext_match = 1
    q_params = len(parse_qs(query, keep_blank_values=True)) if query else 0

    return {
        "url_length": n,
        "digit_count": digit_count,
        "special_count": sum(not ch.isalnum() for ch in raw),
        "has_at": 1 if "@" in raw else 0,
        "has_dash": 1 if "-" in raw else 0,
        "has_dot": 1 if "." in raw else 0,
        "has_double_slash": 1 if "//" in raw else 0,
        "entropy": round(shannon_entropy(raw), 6),
        "hostname_length": len(host),
        "path_length": len(path),
        "query_length": len(query),
        "subdomain_count": subdomain_count,
        "dot_count": raw.count("."),
        "hyphen_count": raw.count("-"),
        "is_ip_host": _is_ip(host_nowww),
        "is_https": 1 if scheme == "https" and "://" in raw else 0,
        "is_punycode": 1 if "xn--" in host else 0,
        "is_shortener": 1 if host_nowww in SHORTENER_DOMAINS else 0,
        "query_param_count": q_params,
        "has_suspicious_ext": ext_match,
        "encoded_char_ratio": round((pct_hits * 3) / n, 6) if n > 0 else 0.0,
        "path_depth": len(path_segs),
        "tld_length": tld_len,
        "digit_ratio": round(digit_count / n, 6) if n > 0 else 0.0,
    }
