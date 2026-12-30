"""Safe, non-executing static analyzer for non-PE files.

SECURITY & HONESTY GUARANTEES:
- NEVER executes uploaded content, macros, JavaScript, or embedded objects.
- NEVER makes network requests.
- Enforces strict archive-entry and decompression limits (zip-bomb protection).
- Emits structured static indicators ONLY — never fabricates ML threat scores,
  clean verdicts, or automated containment eligibility.
"""
from __future__ import annotations

import io
import math
import re
import zipfile
from collections import Counter
from typing import Any, Dict, List

MAX_ZIP_ENTRIES = 256
MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES = 50 * 1024 * 1024  # 50 MiB
MAX_ZIP_COMPRESSION_RATIO = 100.0

_EXECUTABLE_EXTS = (".exe", ".dll", ".scr", ".bat", ".cmd", ".ps1", ".vbs", ".vbe", ".js", ".jse", ".hta", ".msi")
_SCRIPT_EXTS = (".js", ".jse", ".vbs", ".vbe", ".ps1", ".psm1", ".bat", ".cmd", ".sh", ".hta")
_SCRIPT_PATTERNS = (
    ("powershell_encoded_cmd", re.compile(rb"(?i)powershell[^\n]{0,80}-e(?:nc(?:odedcommand)?)?\b")),
    ("invoke_expression", re.compile(rb"(?i)\b(?:invoke-expression|iex)\s*\(")),
    ("base64_decode", re.compile(rb"(?i)\b(?:frombase64string|atob|certutil[^\n]{0,40}-decode)\b")),
    ("wscript_shell", re.compile(rb"(?i)wscript\.shell")),
    ("download_cradle", re.compile(rb"(?i)\b(?:downloadstring|downloadfile|invoke-webrequest|curl|wget)\b")),
    ("dynamic_eval", re.compile(rb"(?i)\b(?:eval|execute)\s*\(")),
)
_PDF_SUSPICIOUS_TOKENS = (
    ("pdf_javascript", re.compile(rb"/JavaScript\b|/JS\b")),
    ("pdf_launch_action", re.compile(rb"/Launch\b")),
    ("pdf_open_action", re.compile(rb"/OpenAction\b")),
    ("pdf_embedded_file", re.compile(rb"/EmbeddedFile\b")),
    ("pdf_uri_action", re.compile(rb"/URI\b")),
)


def _shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    sample = data[:65536]
    length = len(sample)
    counts = Counter(sample)
    return round(-sum((c / length) * math.log2(c / length) for c in counts.values()), 4)


def identify_file_format(data: bytes, filename: str = "") -> str:
    """Identify file format from magic bytes (never trusting extension alone)."""
    if len(data) >= 5 and data[:5] == b"%PDF-":
        return "pdf"
    if len(data) >= 8 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if len(data) >= 3 and data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if len(data) >= 4 and data[:4] == b"GIF8":
        return "gif"
    if len(data) >= 4 and data[:4] == b"\x7fELF":
        return "elf"
    if len(data) >= 8 and data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "ole_legacy_office"
    if len(data) >= 6 and data[:6] == b"7z\xbc\xaf\x27\x1c":
        return "7z"
    if len(data) >= 7 and data[:7] == b"Rar!\x1a\x07\x00":
        return "rar"
    if len(data) >= 4 and data[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                names = set(zf.namelist())
                if "word/document.xml" in names:
                    return "docx"
                if "xl/workbook.xml" in names:
                    return "xlsx"
                if "ppt/presentation.xml" in names:
                    return "pptx"
                if "AndroidManifest.xml" in names:
                    return "apk"
        except (zipfile.BadZipFile, OSError, ValueError):
            pass
        return "zip"
    if len(data) >= 2 and data[:2] == b"MZ":
        return "pe_or_mz"
    lower_name = (filename or "").lower()
    if lower_name.endswith(_SCRIPT_EXTS):
        return "script"
    return "unknown"


def _analyze_pdf(data: bytes) -> Dict[str, Any]:
    indicators: List[str] = [
        name for name, pattern in _PDF_SUSPICIOUS_TOKENS if pattern.search(data)
    ]
    page_count = None
    try:
        import fitz  # type: ignore

        with fitz.open(stream=data, filetype="pdf") as doc:
            page_count = doc.page_count
            if doc.embfile_count() > 0 and "pdf_embedded_file" not in indicators:
                indicators.append("pdf_embedded_file")
    except Exception:
        pass
    return {
        "page_count": page_count,
        "indicators": indicators,
    }


def _analyze_zip_family(data: bytes) -> Dict[str, Any]:
    indicators: List[str] = []
    entry_count = 0
    total_uncompressed = 0
    executable_members: List[str] = []
    has_vba_macro = False
    has_external_rel = False
    zip_bomb_suspected = False

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            infos = zf.infolist()
            entry_count = len(infos)
            if entry_count > MAX_ZIP_ENTRIES:
                indicators.append("archive_excessive_entries")
                zip_bomb_suspected = True
            for info in infos[:MAX_ZIP_ENTRIES]:
                total_uncompressed += info.file_size
                lower = info.filename.lower()
                if lower.endswith("vbaproject.bin"):
                    has_vba_macro = True
                    if "office_vba_macro" not in indicators:
                        indicators.append("office_vba_macro")
                if lower.endswith(_EXECUTABLE_EXTS):
                    executable_members.append(info.filename)
                if lower.endswith(".rels") and info.file_size <= 65536:
                    try:
                        rel_bytes = zf.read(info.filename)
                        if b'TargetMode="External"' in rel_bytes:
                            has_external_rel = True
                    except Exception:
                        pass
                if info.compress_size > 0 and (info.file_size / info.compress_size) > MAX_ZIP_COMPRESSION_RATIO:
                    zip_bomb_suspected = True
            if total_uncompressed > MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES:
                zip_bomb_suspected = True
            if zip_bomb_suspected:
                indicators.append("archive_zip_bomb_risk")
            if executable_members:
                indicators.append("archive_contains_executable")
            if has_external_rel:
                indicators.append("office_external_relationship")
    except (zipfile.BadZipFile, OSError, ValueError):
        indicators.append("archive_malformed")

    return {
        "entry_count": entry_count,
        "total_uncompressed_bytes": total_uncompressed,
        "has_vba_macro": has_vba_macro,
        "has_external_relationship": has_external_rel,
        "zip_bomb_suspected": zip_bomb_suspected,
        "executable_members": executable_members[:20],
        "indicators": indicators,
    }


def _analyze_script(data: bytes) -> Dict[str, Any]:
    sample = data[:262144]
    indicators = [name for name, pat in _SCRIPT_PATTERNS if pat.search(sample)]
    return {"indicators": indicators}


def _analyze_image(data: bytes, fmt: str) -> Dict[str, Any]:
    indicators: List[str] = []
    trailing_bytes = 0
    if fmt == "png":
        marker = b"IEND\xaeB`\x82"
        idx = data.rfind(marker)
        if idx != -1:
            trailing_bytes = len(data) - (idx + len(marker))
    elif fmt == "jpeg":
        idx = data.rfind(b"\xff\xd9")
        if idx != -1:
            trailing_bytes = len(data) - (idx + 2)
    if trailing_bytes > 64:
        indicators.append("image_trailing_payload")
    return {
        "trailing_bytes": max(0, trailing_bytes),
        "indicators": indicators,
    }


def analyze_non_pe_static(data: bytes, filename: str = "") -> Dict[str, Any]:
    """Run safe static inspection for non-PE files without emitting an ML verdict."""
    fmt = identify_file_format(data, filename)
    details: Dict[str, Any] = {}
    if fmt == "pdf":
        details = _analyze_pdf(data)
    elif fmt in ("zip", "docx", "xlsx", "pptx", "apk"):
        details = _analyze_zip_family(data)
    elif fmt == "script":
        details = _analyze_script(data)
    elif fmt in ("png", "jpeg"):
        details = _analyze_image(data, fmt)
    elif fmt == "ole_legacy_office":
        details = {"indicators": ["legacy_ole_container_requires_oletools"]}
    elif fmt in ("7z", "rar", "elf"):
        details = {"indicators": [f"{fmt}_parser_not_installed"]}
    else:
        details = {"indicators": []}

    return {
        "detected_format": fmt,
        "entropy": _shannon_entropy(data),
        "ml_supported": False,
        "executed": False,
        "policy": "alert_only",
        **details,
    }
