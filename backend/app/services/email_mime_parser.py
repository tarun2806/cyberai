"""Safe, isolated MIME parser and deterministic HTML email normalizer.

STRICT SECURITY & PRIVACY GUARANTEES:
- Zero JavaScript execution, zero remote resource/image fetching.
- Strict input-size and part-count resource limits.
- Never trusts email-provided authentication headers as independently verified evidence.
- Preserves URL destinations from <a href="..."> alongside visible text extraction.
- Detects hidden HTML content and image-only bodies without falsely labelling them CLEAN.
- Produces deterministic normalized output; never emits raw email payloads in summary dicts.
"""
from __future__ import annotations

import email
import html
import re
import unicodedata
from dataclasses import dataclass, field
from email import policy
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple

MAX_RAW_EMAIL_BYTES = 5 * 1024 * 1024  # 5 MiB
MAX_MIME_PARTS = 50
MAX_HTML_CHARS = 500_000
MAX_URLS = 200
_IMAGE_ONLY_MIN_VISIBLE_CHARS = 15

_HIDDEN_STYLE_RE = re.compile(
    r"(?:display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?:\.0+)?(?:\s*;|\s*$)"
    r"|font-size\s*:\s*0(?:px|pt|em|%)?(?:\s*;|\s*$)|color\s*:\s*transparent)",
    re.IGNORECASE,
)
_URL_IN_TEXT_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)
_DATASET_ARTIFACT_RE = re.compile(r"\b(?:email_separator|financial_info)\b", re.IGNORECASE)
_TAG_LOOKS_HTML_RE = re.compile(
    r"<(?:!doctype|html|head|body|div|p|br|table|tr|td|a|img|span|style|script|font)\b",
    re.IGNORECASE,
)
_BLOCK_TAGS = frozenset({
    "p", "div", "br", "tr", "td", "th", "li", "h1", "h2", "h3", "h4", "h5", "h6",
    "section", "article", "header", "footer", "blockquote", "pre",
})
_SKIP_TAGS = frozenset({"script", "style", "noscript", "svg", "head", "iframe", "object", "embed"})


@dataclass(frozen=True)
class NormalizedHTMLResult:
    visible_text: str
    extracted_urls: List[str] = field(default_factory=list)
    hidden_text_detected: bool = False
    hidden_text_length: int = 0
    image_count: int = 0
    is_image_only: bool = False
    had_script_or_style: bool = False
    malformed_html_recovered: bool = False
    duplicate_lines_removed: int = 0
    truncated: bool = False


@dataclass(frozen=True)
class ParsedMimeEmail:
    normalized_text: str
    plain_text_present: bool
    html_present: bool
    extracted_urls: List[str] = field(default_factory=list)
    attachment_count: int = 0
    attachment_types: List[str] = field(default_factory=list)
    inline_image_count: int = 0
    hidden_text_detected: bool = False
    is_image_only: bool = False
    had_script_or_style: bool = False
    is_empty: bool = False
    size_limit_exceeded: bool = False
    parse_error: Optional[str] = None
    untrusted_header_metadata: Dict[str, Optional[str]] = field(default_factory=dict)
    content_type_summary: str = "text/plain"
    charset_used: str = "utf-8"

    def to_safe_summary(self) -> Dict[str, object]:
        """Privacy-safe metadata summary containing zero raw email content or PII."""
        return {
            "content_type_summary": self.content_type_summary,
            "plain_text_present": self.plain_text_present,
            "html_present": self.html_present,
            "url_count": len(self.extracted_urls),
            "attachment_count": self.attachment_count,
            "attachment_types": list(self.attachment_types),
            "inline_image_count": self.inline_image_count,
            "hidden_text_detected": self.hidden_text_detected,
            "is_image_only": self.is_image_only,
            "had_script_or_style": self.had_script_or_style,
            "is_empty": self.is_empty,
            "size_limit_exceeded": self.size_limit_exceeded,
            "parse_error": self.parse_error,
            "normalized_text_length": len(self.normalized_text),
        }


class _SafeHTMLExtractor(HTMLParser):
    """Non-executing HTMLParser that extracts visible text, URLs, and hidden/image flags."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.visible_chunks: List[str] = []
        self.hidden_chars: int = 0
        self.urls: List[str] = []
        self.image_count: int = 0
        self.had_script_or_style: bool = False
        self._skip_stack: List[str] = []
        self._hidden_depth: int = 0
        self._tag_hidden_stack: List[bool] = []

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs if k}

        if t in _SKIP_TAGS:
            self._skip_stack.append(t)
            if t in ("script", "style"):
                self.had_script_or_style = True
            return

        if t == "img":
            self.image_count += 1

        if t == "a" and len(self.urls) < MAX_URLS:
            href = html.unescape(attr_map.get("href", "")).strip()
            if href and href.lower().startswith(("http://", "https://")):
                self.urls.append(href)

        is_hidden = "hidden" in attr_map or bool(_HIDDEN_STYLE_RE.search(attr_map.get("style", "")))
        if t not in ("br", "img", "meta", "link", "input", "hr"):
            self._tag_hidden_stack.append(is_hidden)
            if is_hidden:
                self._hidden_depth += 1

        if t in _BLOCK_TAGS:
            self.visible_chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if self._skip_stack and t == self._skip_stack[-1]:
            self._skip_stack.pop()
            return
        if self._tag_hidden_stack:
            was_hidden = self._tag_hidden_stack.pop()
            if was_hidden and self._hidden_depth > 0:
                self._hidden_depth -= 1
        if t in _BLOCK_TAGS:
            self.visible_chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if not data or self._skip_stack:
            return
        stripped = data.strip()
        if not stripped:
            if self._hidden_depth == 0:
                self.visible_chunks.append(" ")
            return
        if self._hidden_depth > 0:
            self.hidden_chars += len(stripped)
            return
        self.visible_chunks.append(data)


def _collapse_duplicate_lines(text: str) -> Tuple[str, int]:
    """Deterministically remove duplicate non-empty boilerplate lines while preserving order."""
    seen = set()
    kept: List[str] = []
    removed = 0
    for line in text.splitlines():
        norm_line = re.sub(r"\s+", " ", line).strip()
        if not norm_line:
            continue
        key = norm_line.lower()
        if len(norm_line) >= 20 and key in seen:
            removed += 1
            continue
        seen.add(key)
        kept.append(norm_line)
    return " ".join(kept), removed


def normalize_html_content(
    raw_html: str,
    *,
    strip_dataset_artifacts: bool = False,
) -> NormalizedHTMLResult:
    """Safely normalize HTML into deterministic visible text + preserved URLs."""
    if not isinstance(raw_html, str) or not raw_html.strip():
        return NormalizedHTMLResult(visible_text="")

    truncated = len(raw_html) > MAX_HTML_CHARS
    sample = raw_html[:MAX_HTML_CHARS]

    extractor = _SafeHTMLExtractor()
    malformed = False
    try:
        extractor.feed(sample)
        extractor.close()
    except Exception:
        malformed = True

    joined = "".join(extractor.visible_chunks)
    if malformed and not joined.strip():
        # Safe regex fallback if HTMLParser hits severely broken markup
        cleaned = re.sub(r"<(?:script|style)\b[^>]*>.*?</(?:script|style)>", " ", sample, flags=re.I | re.S)
        joined = re.sub(r"<[^>]+>", " ", cleaned)

    joined = html.unescape(joined)
    joined = unicodedata.normalize("NFKC", joined)
    if strip_dataset_artifacts:
        joined = _DATASET_ARTIFACT_RE.sub(" ", joined)

    deduped, dup_removed = _collapse_duplicate_lines(joined)
    normalized = re.sub(r"\s+", " ", deduped).strip().lower()

    # Preserve both <a href> and plain http(s) URLs found in visible text
    urls = list(dict.fromkeys(extractor.urls + _URL_IN_TEXT_RE.findall(sample)))[:MAX_URLS]
    is_image_only = extractor.image_count > 0 and len(normalized) < _IMAGE_ONLY_MIN_VISIBLE_CHARS

    return NormalizedHTMLResult(
        visible_text=normalized,
        extracted_urls=urls,
        hidden_text_detected=extractor.hidden_chars > 0,
        hidden_text_length=extractor.hidden_chars,
        image_count=extractor.image_count,
        is_image_only=is_image_only,
        had_script_or_style=extractor.had_script_or_style,
        malformed_html_recovered=malformed,
        duplicate_lines_removed=dup_removed,
        truncated=truncated,
    )


def _decode_part_payload(part: email.message.Message) -> Tuple[str, str]:
    charset = part.get_content_charset() or "utf-8"
    try:
        payload = part.get_payload(decode=True)
    except Exception:
        payload = None
    if isinstance(payload, bytes):
        try:
            return payload.decode(charset, errors="replace"), charset
        except LookupError:
            return payload.decode("utf-8", errors="replace"), "utf-8"
    raw = part.get_payload()
    return (raw if isinstance(raw, str) else ""), charset


def parse_mime_email(raw_message: bytes | str) -> ParsedMimeEmail:
    """Safely parse raw MIME/RFC822 bytes or string without executing or fetching content."""
    if raw_message is None:
        return ParsedMimeEmail(normalized_text="", plain_text_present=False, html_present=False, is_empty=True)

    if isinstance(raw_message, str):
        raw_bytes = raw_message.encode("utf-8", errors="replace")
    elif isinstance(raw_message, (bytes, bytearray)):
        raw_bytes = bytes(raw_message)
    else:
        return ParsedMimeEmail(
            normalized_text="",
            plain_text_present=False,
            html_present=False,
            is_empty=True,
            parse_error="INVALID_INPUT_TYPE",
        )

    if not raw_bytes.strip():
        return ParsedMimeEmail(normalized_text="", plain_text_present=False, html_present=False, is_empty=True)

    if len(raw_bytes) > MAX_RAW_EMAIL_BYTES:
        return ParsedMimeEmail(
            normalized_text="",
            plain_text_present=False,
            html_present=False,
            is_empty=True,
            size_limit_exceeded=True,
            parse_error="MAX_RAW_EMAIL_BYTES_EXCEEDED",
        )

    try:
        msg = email.message_from_bytes(raw_bytes, policy=policy.compat32)
    except Exception:
        return ParsedMimeEmail(
            normalized_text="",
            plain_text_present=False,
            html_present=False,
            is_empty=True,
            parse_error="MIME_PARSE_ERROR",
        )

    # Record header strings explicitly marked UNTRUSTED (never verified auth evidence)
    untrusted_headers: Dict[str, Optional[str]] = {
        "has_authentication_results_header": "yes" if msg.get("Authentication-Results") else "no",
        "has_received_spf_header": "yes" if msg.get("Received-SPF") else "no",
        "content_type": msg.get_content_type(),
    }

    plain_parts: List[str] = []
    html_parts: List[str] = []
    attachment_types: List[str] = []
    inline_images = 0
    charset_used = "utf-8"
    part_count = 0

    for part in msg.walk():
        part_count += 1
        if part_count > MAX_MIME_PARTS:
            break
        ctype = (part.get_content_type() or "").lower()
        disp = (part.get_content_disposition() or "").lower()
        if part.is_multipart():
            continue
        if disp == "attachment":
            attachment_types.append(ctype)
            continue
        if ctype.startswith("image/"):
            inline_images += 1
            continue
        if ctype == "text/plain":
            text, cs = _decode_part_payload(part)
            charset_used = cs
            if text.strip():
                plain_parts.append(text)
        elif ctype == "text/html":
            text, cs = _decode_part_payload(part)
            charset_used = cs
            if text.strip():
                html_parts.append(text)

    # Avoid duplicating multipart/alternative: prefer plain text for body while STILL
    # parsing HTML for URLs, hidden text, scripts, and image-only detection.
    html_res = (
        normalize_html_content("\n".join(html_parts))
        if html_parts
        else None
    )
    plain_raw = "\n".join(plain_parts).strip()

    # Handle raw HTML strings passed without MIME Content-Type headers
    if not html_parts and plain_raw and _TAG_LOOKS_HTML_RE.search(plain_raw):
        html_res = normalize_html_content(plain_raw)
        normalized_text = html_res.visible_text
        html_present = True
        plain_present = False
        ct_summary = "text/html"
    elif plain_raw and html_res is not None:
        p_norm = re.sub(r"\s+", " ", html.unescape(unicodedata.normalize("NFKC", plain_raw))).strip().lower()
        normalized_text = p_norm
        html_present = True
        plain_present = True
        ct_summary = "multipart/alternative"
    elif html_res is not None:
        normalized_text = html_res.visible_text
        html_present = True
        plain_present = False
        ct_summary = "text/html"
    else:
        p_norm = re.sub(r"\s+", " ", html.unescape(unicodedata.normalize("NFKC", plain_raw))).strip().lower()
        normalized_text = p_norm
        html_present = False
        plain_present = bool(p_norm)
        ct_summary = "text/plain"

    plain_urls = _URL_IN_TEXT_RE.findall(plain_raw) if plain_raw else []
    html_urls = html_res.extracted_urls if html_res is not None else []
    all_urls = list(dict.fromkeys(plain_urls + html_urls))[:MAX_URLS]

    total_images = inline_images + (html_res.image_count if html_res is not None else 0)
    is_image_only = (total_images > 0 and len(normalized_text) < _IMAGE_ONLY_MIN_VISIBLE_CHARS)
    is_empty = (not normalized_text) and (total_images == 0) and (len(attachment_types) == 0)

    return ParsedMimeEmail(
        normalized_text=normalized_text,
        plain_text_present=plain_present,
        html_present=html_present,
        extracted_urls=all_urls,
        attachment_count=len(attachment_types),
        attachment_types=attachment_types,
        inline_image_count=total_images,
        hidden_text_detected=bool(html_res and html_res.hidden_text_detected),
        is_image_only=is_image_only,
        had_script_or_style=bool(html_res and html_res.had_script_or_style),
        is_empty=is_empty,
        untrusted_header_metadata=untrusted_headers,
        content_type_summary=ct_summary,
        charset_used=charset_used,
    )
