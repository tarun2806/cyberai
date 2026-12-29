"""Phase 15 synthetic email corpus, adversarial HTML, metamorphic & decision-engine regression tests."""
from collections import Counter

from app.services.email_decision_engine import evaluate_email_decision
from app.services.email_intelligence import extract_structural_features
from app.services.email_mime_parser import (
    MAX_HTML_CHARS,
    MAX_URLS,
    normalize_html_content,
    parse_mime_email,
)
from tests.fixtures.synthetic_email_corpus import (
    build_synthetic_corpus,
    summarize_synthetic_corpus,
)


def test_corpus_deterministic_and_reserved_domains_only():
    c1 = build_synthetic_corpus()
    c2 = build_synthetic_corpus()
    assert [f.fixture_id for f in c1] == [f.fixture_id for f in c2]
    assert len(c1) == 38

    summary = summarize_synthetic_corpus(c1)
    assert summary["by_category"] == {
        "legitimate": 10,
        "phishing": 10,
        "ambiguous": 6,
        "adversarial_html": 12,
    }
    assert summary["benchmark_claim"] == "FUNCTIONAL_AND_SECURITY_REGRESSION_ONLY_NOT_MODEL_ACCURACY"

    # Every sender domain must strictly use reserved .test or .invalid TLDs
    for fx in c1:
        if fx.sender:
            assert fx.sender.endswith((".test", ".invalid"))


def test_all_corpus_fixtures_parse_safely_without_crashing():
    for fx in build_synthetic_corpus():
        parsed = parse_mime_email(fx.raw_bytes)
        if fx.expect_size_exceeded:
            assert parsed.size_limit_exceeded is True
            continue
        if fx.expect_empty:
            assert parsed.is_empty is True
            continue
        assert parsed.html_present is fx.expect_html
        assert parsed.is_image_only is fx.expect_image_only
        assert parsed.hidden_text_detected is fx.expect_hidden_text
        assert parsed.had_script_or_style is fx.expect_script_or_style
        assert parsed.attachment_count == fx.expect_attachment_count
        if fx.expect_url_substr:
            assert any(fx.expect_url_substr in u for u in parsed.extracted_urls)
        # Privacy-safe summary must never leak script payloads or raw HTML
        safe = str(parsed.to_safe_summary())
        assert "<script>" not in safe.lower()
        assert "fetch(" not in safe.lower()


def test_adversarial_html_resource_limits_and_comments():
    # Excessive links capped at MAX_URLS
    adv_links = next(f for f in build_synthetic_corpus() if f.fixture_id == "adv_09_excessive_links")
    parsed_links = parse_mime_email(adv_links.raw_bytes)
    assert len(parsed_links.extracted_urls) <= MAX_URLS

    # Oversized HTML truncated cleanly
    huge_html = "<p>hello</p>" + ("a" * (MAX_HTML_CHARS + 5000))
    res_huge = normalize_html_content(huge_html)
    assert res_huge.truncated is True

    # Comments containing misleading phishing text do not pollute visible text
    adv_comment = next(f for f in build_synthetic_corpus() if f.fixture_id == "adv_08_comment_misleading_text")
    parsed_comment = parse_mime_email(adv_comment.raw_bytes)
    assert "wire transfer" not in parsed_comment.normalized_text
    assert "benign update" in parsed_comment.normalized_text

    # Script/style/iframe stripped cleanly
    adv_active = next(f for f in build_synthetic_corpus() if f.fixture_id == "adv_03_script_style_svg_iframe")
    parsed_active = parse_mime_email(adv_active.raw_bytes)
    assert "fetch(" not in parsed_active.normalized_text
    assert "display:block" not in parsed_active.normalized_text
    assert "clean visible message body" in parsed_active.normalized_text


def test_metamorphic_equivalences():
    # Entities vs decoded characters
    assert (
        normalize_html_content("<p>Hello&nbsp;&amp;&nbsp;World</p>").visible_text
        == normalize_html_content("<p>Hello & World</p>").visible_text
    )
    # Whitespace & casing equivalence
    assert (
        normalize_html_content("<div>  Quarterly   UPDATE\n\tReady  </div>").visible_text
        == normalize_html_content("<p>quarterly update ready</p>").visible_text
    )
    # Duplicate boilerplate collapse
    line = "Synthetic repeated corporate disclaimer notice line."
    r_dup = normalize_html_content(f"<p>Body.</p><p>{line}</p><p>{line}</p><p>{line}</p>")
    r_one = normalize_html_content(f"<p>Body.</p><p>{line}</p>")
    assert r_dup.visible_text == r_one.visible_text
    # Header order invariance
    m1 = b"From: a@example.test\r\nSubject: Hi\r\nContent-Type: text/plain\r\n\r\nSame body."
    m2 = b"Subject: Hi\r\nContent-Type: text/plain\r\nFrom: a@example.test\r\n\r\nSame body."
    assert parse_mime_email(m1).normalized_text == parse_mime_email(m2).normalized_text
    # Charset equivalence (UTF-8 vs latin-1)
    u8 = b"Content-Type: text/plain; charset=utf-8\r\n\r\n" + "café".encode("utf-8")
    l1 = b"Content-Type: text/plain; charset=latin-1\r\n\r\n" + "café".encode("latin-1")
    assert parse_mime_email(u8).normalized_text == parse_mime_email(l1).normalized_text


def test_meaningful_differences_remain_detectable():
    # Visible anchor text differs from href destination
    p = parse_mime_email(
        '<a href="https://collector.invalid/steal">https://trusted.test/login</a>'
    )
    assert any("collector.invalid/steal" in u for u in p.extracted_urls)
    assert "trusted.test/login" in p.normalized_text

    # Image-only vs text-bearing
    img = parse_mime_email('<img src="https://x.invalid/a.png" />')
    txt = parse_mime_email('<img src="https://x.invalid/a.png" /><p>This is a full readable newsletter paragraph.</p>')
    assert img.is_image_only is True
    assert txt.is_image_only is False


def test_decision_engine_semantics_on_synthetic_fixtures():
    # Missing auth metadata stays UNKNOWN (even with untrusted raw header present)
    ambig_untrusted = next(f for f in build_synthetic_corpus() if f.fixture_id == "ambig_06_missing_auth_metadata")
    parsed_u = parse_mime_email(ambig_untrusted.raw_bytes)
    assert parsed_u.untrusted_header_metadata["has_authentication_results_header"] == "yes"
    intel_u = extract_structural_features(parsed_u.normalized_text, sender=ambig_untrusted.sender)
    dec_u = evaluate_email_decision(model_probability=0.80, intelligence=intel_u)
    assert dec_u.authentication_status == "UNKNOWN_NOT_PROVIDED"
    assert dec_u.decision_class == "SUSPICIOUS_REVIEW"
    assert dec_u.automated_action_eligible is False

    # Image-only phishing lure fails closed as INSUFFICIENT_EVIDENCE
    img_lure = next(f for f in build_synthetic_corpus() if f.fixture_id == "phish_10_html_image_only_lure")
    parsed_img = parse_mime_email(img_lure.raw_bytes)
    dec_img = evaluate_email_decision(model_probability=0.05, is_image_only=parsed_img.is_image_only)
    assert dec_img.decision_class == "INSUFFICIENT_EVIDENCE"
    assert dec_img.recommended_action == "NO_ACTION_INVALID_INPUT"

    # Hidden decorative HTML alone never produces CONFIRMED_FINDING
    dec_hid = evaluate_email_decision(model_probability=0.35, hidden_text_detected=True)
    assert dec_hid.decision_class == "SUSPICIOUS_REVIEW"
    assert dec_hid.decision_class != "CONFIRMED_FINDING"

    # Corroborated phishing fixture escalates for verification (never auto-confirmed)
    phish = next(f for f in build_synthetic_corpus() if f.fixture_id == "phish_01_credential_harvest")
    parsed_p = parse_mime_email(phish.raw_bytes)
    intel_p = extract_structural_features(
        parsed_p.normalized_text,
        sender=phish.sender,
        reply_to=phish.reply_to,
        auth_results=phish.auth_results,
    )
    dec_p = evaluate_email_decision(model_probability=0.92, intelligence=intel_p)
    assert dec_p.decision_class == "HIGH_CONFIDENCE_PHISHING"
    assert dec_p.recommended_action == "ESCALATE_FOR_VERIFICATION"
    assert dec_p.automated_action_eligible is False

    # Legitimate urgent notification with passing auth held at MONITOR / SUSPICIOUS_REVIEW
    urg = next(f for f in build_synthetic_corpus() if f.fixture_id == "ambig_01_legit_urgent")
    parsed_urg = parse_mime_email(urg.raw_bytes)
    intel_urg = extract_structural_features(
        parsed_urg.normalized_text, sender=urg.sender, auth_results=urg.auth_results
    )
    dec_urg = evaluate_email_decision(model_probability=0.12, intelligence=intel_urg)
    assert dec_urg.decision_class == "LOW_RISK"
    assert dec_urg.recommended_action == "MONITOR"
