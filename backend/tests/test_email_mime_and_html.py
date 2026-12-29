"""Comprehensive tests for Phase 12 safe MIME parsing, HTML normalization & adversarial robustness."""
import base64
from email.message import EmailMessage

from app.services.email_decision_engine import evaluate_email_decision
from app.services.email_mime_parser import (
    MAX_RAW_EMAIL_BYTES,
    normalize_html_content,
    parse_mime_email,
)


def test_multipart_alternative_no_duplication_and_preserves_urls():
    msg = EmailMessage()
    msg["From"] = "news@example.com"
    msg["To"] = "user@example.com"
    msg["Subject"] = "Weekly Update"
    msg.set_content("Weekly summary text for our readers.")
    msg.add_alternative(
        '<html><body><p>Weekly summary text for our readers.</p>'
        '<a href="https://example.com/article">Read more</a></body></html>',
        subtype="html",
    )
    parsed = parse_mime_email(msg.as_bytes())
    assert parsed.plain_text_present is True
    assert parsed.html_present is True
    assert parsed.content_type_summary == "multipart/alternative"
    # Text is not duplicated from both plain and HTML alternatives
    assert parsed.normalized_text.count("weekly summary text") == 1
    assert "https://example.com/article" in parsed.extracted_urls


def test_multipart_mixed_attachment_and_inline_image_metadata_only():
    msg = EmailMessage()
    msg["Subject"] = "Report"
    msg.set_content("Please see attached report.")
    msg.add_attachment(b"%PDF-1.4 dummy", maintype="application", subtype="pdf", filename="report.pdf")
    msg.add_attachment(b"\x89PNG\r\n", maintype="image", subtype="png", filename="logo.png", disposition="inline")

    parsed = parse_mime_email(msg.as_bytes())
    assert parsed.attachment_count == 1
    assert parsed.attachment_types == ["application/pdf"]
    assert parsed.inline_image_count == 1
    summary = parsed.to_safe_summary()
    assert "please see attached" not in str(summary).lower()
    assert summary["attachment_count"] == 1


def test_base64_and_charset_decoding():
    raw_body = "Monthly statement ready — café résumé."
    encoded = base64.b64encode(raw_body.encode("utf-8")).decode("ascii")
    raw_mime = (
        "MIME-Version: 1.0\r\n"
        "Content-Type: text/plain; charset=utf-8\r\n"
        "Content-Transfer-Encoding: base64\r\n\r\n"
        f"{encoded}\r\n"
    ).encode("ascii")
    parsed = parse_mime_email(raw_mime)
    assert "café" in parsed.normalized_text
    assert "résumé" in parsed.normalized_text


def test_script_style_removed_and_entities_decoded_no_execution():
    html_doc = (
        "<html><head><style>body{color:red}</style>"
        "<script>alert('xss'); fetch('https://evil.example/steal')</script></head>"
        "<body><p>Hello&nbsp;&amp;&nbsp;Welcome &lt;Team&gt;</p>"
        '<a href="https://login.example.com/verify">Click here</a></body></html>'
    )
    res = normalize_html_content(html_doc)
    assert res.had_script_or_style is True
    assert "alert(" not in res.visible_text
    assert "color:red" not in res.visible_text
    assert "hello & welcome <team>" in res.visible_text
    assert "https://login.example.com/verify" in res.extracted_urls


def test_hidden_html_content_detected_and_not_silently_dropped_from_flags():
    html_doc = (
        '<html><body><p>Regular newsletter update.</p>'
        '<div style="display:none">urgent verify password immediately</div>'
        '<span hidden>secret phishing lure</span></body></html>'
    )
    res = normalize_html_content(html_doc)
    assert res.hidden_text_detected is True
    assert res.hidden_text_length > 10

    decision = evaluate_email_decision(
        model_probability=0.45,
        hidden_text_detected=res.hidden_text_detected,
    )
    assert "hidden_html_text_detected" in decision.weak_heuristic_signals
    assert decision.decision_class == "SUSPICIOUS_REVIEW"


def test_equivalent_html_formatting_produces_consistent_normalized_text():
    v1 = "<div><p>Your invoice is ready for review.</p></div>"
    v2 = "<html><body><div>   <p>Your   invoice\n\tis ready for review.</p>  </div></body></html>"
    v3 = "<p>Your&nbsp;invoice is ready for review.</p>"
    r1 = normalize_html_content(v1)
    r2 = normalize_html_content(v2)
    r3 = normalize_html_content(v3)
    assert r1.visible_text == r2.visible_text == r3.visible_text


def test_duplicate_boilerplate_footer_collapsed():
    line = "This is a standard corporate confidentiality footer notice."
    html_doc = f"<p>Hello world.</p><p>{line}</p><p>{line}</p><p>{line}</p>"
    res = normalize_html_content(html_doc)
    assert res.duplicate_lines_removed == 2
    assert res.visible_text.count("confidentiality footer notice") == 1


def test_image_only_email_fails_closed_as_insufficient_evidence():
    html_doc = '<html><body><img src="https://tracker.example/open.png" alt="" /></body></html>'
    parsed = parse_mime_email(html_doc)
    assert parsed.is_image_only is True

    decision = evaluate_email_decision(
        model_probability=0.05,
        is_image_only=parsed.is_image_only,
    )
    assert decision.decision_class == "INSUFFICIENT_EVIDENCE"
    assert decision.recommended_action == "NO_ACTION_INVALID_INPUT"
    assert decision.model_probability is None


def test_malformed_html_and_empty_and_oversized_mime_safe():
    res_broken = normalize_html_content("<html><body><div><p>Broken <b>markup <a href='https://a.example'>link")
    assert "broken" in res_broken.visible_text

    res_empty = parse_mime_email(b"   \r\n")
    assert res_empty.is_empty is True

    res_huge = parse_mime_email(b"a" * (MAX_RAW_EMAIL_BYTES + 10))
    assert res_huge.size_limit_exceeded is True
    assert res_huge.parse_error == "MAX_RAW_EMAIL_BYTES_EXCEEDED"


def test_email_provided_auth_headers_marked_untrusted_only():
    raw = (
        "Authentication-Results: spf=pass dkim=pass dmarc=pass\r\n"
        "Content-Type: text/plain\r\n\r\n"
        "Hello, please review."
    ).encode("utf-8")
    parsed = parse_mime_email(raw)
    assert parsed.untrusted_header_metadata["has_authentication_results_header"] == "yes"
    # Passing raw header alone never upgrades decision engine without verified metadata
    decision = evaluate_email_decision(model_probability=0.80)
    assert decision.authentication_status == "UNKNOWN_NOT_PROVIDED"
    assert decision.decision_class == "SUSPICIOUS_REVIEW"


def test_dataset_artifact_stripping_flag_works_when_enabled():
    raw = "Click here email_separator financial_info for update"
    res_keep = normalize_html_content(raw, strip_dataset_artifacts=False)
    res_strip = normalize_html_content(raw, strip_dataset_artifacts=True)
    assert "email_separator" in res_keep.visible_text
    assert "email_separator" not in res_strip.visible_text
    assert "financial_info" not in res_strip.visible_text
