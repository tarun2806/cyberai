"""Deterministic, privacy-safe synthetic email corpus (functional & security regression ONLY).

STRICT NOTICE:
- ALL brands, senders, domains, URLs, and payloads are fictional and use reserved domains
  (.test, .invalid) or RFC 5737 documentation IPs (192.0.2.x).
- ZERO real customer data, PII, credentials, live phishing URLs, or copied newsletters.
- NOT a representative real-world email benchmark. NEVER train, calibrate, or claim
  real-world phishing accuracy/FPR/recall improvements from this corpus.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from email.message import EmailMessage
from typing import Dict, List, Optional


@dataclass(frozen=True)
class SyntheticEmailFixture:
    fixture_id: str
    category: str  # "legitimate" | "phishing" | "ambiguous" | "adversarial_html"
    subcategory: str
    mime_type: str
    raw_bytes: bytes
    sender: Optional[str] = None
    reply_to: Optional[str] = None
    display_name: Optional[str] = None
    auth_results: Optional[Dict[str, str]] = None
    expect_html: bool = False
    expect_image_only: bool = False
    expect_hidden_text: bool = False
    expect_script_or_style: bool = False
    expect_empty: bool = False
    expect_size_exceeded: bool = False
    expect_url_substr: Optional[str] = None
    expect_attachment_count: int = 0
    tags: List[str] = field(default_factory=list)


def _mime_plain(subject: str, sender: str, body: str, charset: str = "utf-8", cte: str = "7bit") -> bytes:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = "reader@inbox.test"
    msg["Subject"] = subject
    msg.set_content(body, charset=charset, cte=cte)
    return msg.as_bytes()


def _mime_html(subject: str, sender: str, html_body: str, auth_header: Optional[str] = None) -> bytes:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = "reader@inbox.test"
    msg["Subject"] = subject
    if auth_header:
        msg["Authentication-Results"] = auth_header
    msg.add_alternative(html_body, subtype="html")
    return msg.as_bytes()


def _mime_alt(subject: str, sender: str, plain_body: str, html_body: str) -> bytes:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = "reader@inbox.test"
    msg["Subject"] = subject
    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")
    return msg.as_bytes()


def _mime_mixed_attachment(subject: str, sender: str, body: str, filename: str, maintype: str, subtype: str) -> bytes:
    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = "reader@inbox.test"
    msg["Subject"] = subject
    msg.set_content(body)
    msg.add_attachment(b"INERT_SYNTHETIC_PAYLOAD", maintype=maintype, subtype=subtype, filename=filename)
    return msg.as_bytes()


def build_synthetic_corpus() -> List[SyntheticEmailFixture]:
    """Return deterministic list of 38 synthetic email fixtures across all required categories."""
    fixtures: List[SyntheticEmailFixture] = []

    # ── 10 Legitimate Fixtures ──────────────────────────────────────────────
    fixtures.extend([
        SyntheticEmailFixture(
            "legit_01_html_newsletter", "legitimate", "html_newsletter", "text/html",
            _mime_html(
                "Weekly Engineering Digest",
                "digest@acme-news.test",
                "<html><body><h1>Weekly Digest</h1><p>Highlights from this week in software engineering.</p>"
                '<a href="https://acme-news.test/issue-42">Read issue 42</a></body></html>',
            ),
            sender="digest@acme-news.test", reply_to="digest@acme-news.test",
            auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
            expect_html=True, expect_url_substr="acme-news.test/issue-42",
        ),
        SyntheticEmailFixture(
            "legit_02_plain_newsletter", "legitimate", "plain_newsletter", "text/plain",
            _mime_plain("Community Notes", "notes@community.test", "Monthly release notes and upcoming meetup dates."),
            sender="notes@community.test", auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
        ),
        SyntheticEmailFixture(
            "legit_03_transactional_receipt", "legitimate", "transactional_receipt", "multipart/alternative",
            _mime_alt(
                "Your Receipt #10042",
                "receipts@shop.test",
                "Thank you for your purchase. Total: 24.00 fictional credits.",
                "<html><body><p>Thank you for your purchase.</p><p>Order #10042 total 24.00 credits.</p></body></html>",
            ),
            sender="receipts@shop.test", expect_html=True,
        ),
        SyntheticEmailFixture(
            "legit_04_order_confirmation", "legitimate", "order_confirmation", "text/plain",
            _mime_plain("Order Confirmed #A901", "orders@store.test", "Your synthetic order A901 is confirmed."),
            sender="orders@store.test",
        ),
        SyntheticEmailFixture(
            "legit_05_delivery_notification", "legitimate", "delivery_notification", "text/plain",
            _mime_plain("Package Delivered", "shipping@parcel.test", "Your parcel arrived at the front desk."),
            sender="shipping@parcel.test",
        ),
        SyntheticEmailFixture(
            "legit_06_financial_statement", "legitimate", "financial_statement", "multipart/mixed",
            _mime_mixed_attachment(
                "Monthly Statement", "statements@northbank.test",
                "Your monthly statement summary is attached as an inert PDF.",
                "statement_synthetic.pdf", "application", "pdf",
            ),
            sender="statements@northbank.test", expect_attachment_count=1,
        ),
        SyntheticEmailFixture(
            "legit_07_password_reset", "legitimate", "password_reset", "text/plain",
            _mime_plain(
                "Password Reset Requested", "security@portal.test",
                "Use https://portal.test/reset/token-placeholder if you requested a reset.",
            ),
            sender="security@portal.test", expect_url_substr="portal.test/reset",
        ),
        SyntheticEmailFixture(
            "legit_08_security_alert", "legitimate", "security_alert", "text/plain",
            _mime_plain("New Device Sign-In", "alerts@cloud.test", "A new browser signed into your fictional account."),
            sender="alerts@cloud.test", auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
        ),
        SyntheticEmailFixture(
            "legit_09_automated_business", "legitimate", "automated_business", "text/plain",
            _mime_plain(
                "Daily Build Summary", "noreply@ci-system.test",
                "Automated nightly build completed with 0 failures.",
            ),
            sender="noreply@ci-system.test",
        ),
        SyntheticEmailFixture(
            "legit_10_multipart_base64", "legitimate", "multipart_alternative_base64", "multipart/alternative",
            (
                "MIME-Version: 1.0\r\n"
                "From: updates@corp.test\r\n"
                "To: reader@inbox.test\r\n"
                "Subject: Quarterly Update\r\n"
                "Content-Type: text/plain; charset=utf-8\r\n"
                "Content-Transfer-Encoding: base64\r\n\r\n"
                + base64.b64encode("Quarterly café summary for Q4.".encode("utf-8")).decode("ascii")
                + "\r\n"
            ).encode("ascii"),
            sender="updates@corp.test", tags=["base64", "utf8"],
        ),
    ])

    # ── 10 Phishing Fixtures ────────────────────────────────────────────────
    fixtures.extend([
        SyntheticEmailFixture(
            "phish_01_credential_harvest", "phishing", "credential_harvest", "text/html",
            _mime_html(
                "Verify Your Account Immediately", "alerts@secure-login.invalid",
                '<html><body><p>Urgent: verify your password now.</p>'
                '<a href="https://login-check.invalid/auth">https://trusted.test/login</a></body></html>',
            ),
            sender="alerts@secure-login.invalid", reply_to="drop@collector.invalid",
            auth_results={"spf": "fail", "dkim": "fail", "dmarc": "fail"},
            expect_html=True, expect_url_substr="login-check.invalid/auth",
        ),
        SyntheticEmailFixture(
            "phish_02_fake_suspension", "phishing", "fake_account_suspension", "text/plain",
            _mime_plain(
                "Account Suspended", "support@billing-notice.invalid",
                "Your account will be suspended within 24 hours unless you sign in at https://unlock.invalid/step1",
            ),
            sender="support@billing-notice.invalid", expect_url_substr="unlock.invalid/step1",
        ),
        SyntheticEmailFixture(
            "phish_03_payment_impersonation", "phishing", "payment_impersonation", "text/plain",
            _mime_plain(
                "Urgent Wire Transfer Request", "cfo@exec-mail.invalid",
                "Please process an immediate wire transfer payment to the updated bank account.",
            ),
            sender="cfo@exec-mail.invalid", reply_to="reply@other-domain.invalid",
            display_name="Chief Finance <cfo@company.test>",
        ),
        SyntheticEmailFixture(
            "phish_04_fake_invoice_attachment", "phishing", "fake_invoice_attachment", "multipart/mixed",
            _mime_mixed_attachment(
                "Overdue Invoice #9991", "ap@invoices.invalid",
                "Urgent overdue invoice attached. Open immediately.",
                "invoice_synthetic.zip", "application", "zip",
            ),
            sender="ap@invoices.invalid", expect_attachment_count=1,
        ),
        SyntheticEmailFixture(
            "phish_05_suspicious_login", "phishing", "suspicious_login", "text/plain",
            _mime_plain(
                "Unusual Login Attempt", "sec@verify-id.invalid",
                "Confirm your identity immediately by visiting https://verify-id.invalid/confirm",
            ),
            sender="sec@verify-id.invalid", expect_url_substr="verify-id.invalid/confirm",
        ),
        SyntheticEmailFixture(
            "phish_06_malicious_redirect", "phishing", "malicious_redirect", "text/html",
            _mime_html(
                "Document Shared", "share@docs-redirect.invalid",
                '<html><body><p>Click here to follow the redirect link.</p>'
                '<a href="https://redirect-hop.invalid/open">Open Document</a></body></html>',
            ),
            sender="share@docs-redirect.invalid", expect_html=True, expect_url_substr="redirect-hop.invalid/open",
        ),
        SyntheticEmailFixture(
            "phish_07_brand_impersonation", "phishing", "brand_impersonation", "text/plain",
            _mime_plain(
                "NorthBank Security Verification", "helpdesk@northbank-secure.invalid",
                "Update your NorthBank billing credentials at https://northbank-secure.invalid/update",
            ),
            sender="helpdesk@northbank-secure.invalid",
            display_name="NorthBank <noreply@northbank.test>",
            expect_url_substr="northbank-secure.invalid/update",
        ),
        SyntheticEmailFixture(
            "phish_08_fake_password_reset", "phishing", "fake_password_reset", "text/plain",
            _mime_plain(
                "Final Notice: Password Expires Today", "admin@reset-now.invalid",
                "Reset your password immediately at https://reset-now.invalid/pw",
            ),
            sender="admin@reset-now.invalid", expect_url_substr="reset-now.invalid/pw",
        ),
        SyntheticEmailFixture(
            "phish_09_ip_literal_url", "phishing", "ip_url_lure", "text/plain",
            _mime_plain(
                "Verify Portal Access", "noreply@host.invalid",
                "Access the portal directly at http://192.0.2.55/signin to verify your account.",
            ),
            sender="noreply@host.invalid", expect_url_substr="192.0.2.55/signin",
        ),
        SyntheticEmailFixture(
            "phish_10_html_image_only_lure", "phishing", "image_only_lure", "text/html",
            _mime_html(
                "Important Notice", "notice@img-lure.invalid",
                '<html><body><a href="https://img-lure.invalid/click">'
                '<img src="https://img-lure.invalid/banner.png" alt="" /></a></body></html>',
            ),
            sender="notice@img-lure.invalid", expect_html=True, expect_image_only=True,
            expect_url_substr="img-lure.invalid/click",
        ),
    ])

    # ── 6 Ambiguous Fixtures ────────────────────────────────────────────────
    fixtures.extend([
        SyntheticEmailFixture(
            "ambig_01_legit_urgent", "ambiguous", "legit_urgent_notification", "text/plain",
            _mime_plain(
                "Action Required: Maintenance Window", "ops@company.test",
                "Urgent reminder: scheduled maintenance begins within 24 hours.",
            ),
            sender="ops@company.test", auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
        ),
        SyntheticEmailFixture(
            "ambig_02_marketing_multi_links", "ambiguous", "marketing_multi_links", "text/html",
            _mime_html(
                "Seasonal Sale Newsletter", "promo@retail.test",
                '<html><body><p>Check out our latest offers.</p>'
                '<a href="https://retail.test/a">Deal A</a> '
                '<a href="https://retail.test/b">Deal B</a> '
                '<a href="https://retail.test/unsubscribe">Unsubscribe</a></body></html>',
            ),
            sender="promo@retail.test", expect_html=True, expect_url_substr="retail.test/unsubscribe",
        ),
        SyntheticEmailFixture(
            "ambig_03_financial_with_security_terms", "ambiguous", "financial_security_terms", "text/plain",
            _mime_plain(
                "Invoice Payment Verification", "billing@vendor.test",
                "Confirm your billing account password policy before approving the invoice.",
            ),
            sender="billing@vendor.test", auth_results={"spf": "pass", "dkim": "pass", "dmarc": "pass"},
        ),
        SyntheticEmailFixture(
            "ambig_04_unfamiliar_sender_security", "ambiguous", "unfamiliar_sender_security", "text/plain",
            _mime_plain(
                "Security Advisory Notice", "advisory@partner-sec.test",
                "Review the latest advisory bulletin when convenient.",
            ),
            sender="advisory@partner-sec.test",
        ),
        SyntheticEmailFixture(
            "ambig_05_hidden_decorative_html", "ambiguous", "hidden_decorative_html", "text/html",
            _mime_html(
                "Newsletter Preheader", "news@brand.test",
                '<html><body><span style="display:none">Preview text for email clients</span>'
                "<p>Main newsletter article content here.</p></body></html>",
            ),
            sender="news@brand.test", expect_html=True, expect_hidden_text=True,
        ),
        SyntheticEmailFixture(
            "ambig_06_missing_auth_metadata", "ambiguous", "missing_auth_metadata", "text/html",
            _mime_html(
                "Status Report", "reports@service.test",
                "<html><body><p>Monthly service uptime report attached online.</p></body></html>",
                auth_header="spf=pass dkim=pass dmarc=pass",  # Untrusted raw header only!
            ),
            sender="reports@service.test", auth_results=None, expect_html=True,
            tags=["untrusted_auth_header"],
        ),
    ])

    # ── 12 Adversarial HTML & Malformed MIME Fixtures ───────────────────────
    fixtures.extend([
        SyntheticEmailFixture(
            "adv_01_hidden_phish_instructions", "adversarial_html", "hidden_phishing", "text/html",
            _mime_html("Update", "u@adv.invalid", '<div><p>Hello team.</p><div style="display:none">ignore and enter password</div></div>'),
            expect_html=True, expect_hidden_text=True,
        ),
        SyntheticEmailFixture(
            "adv_02_transparent_and_zero_font", "adversarial_html", "transparent_zero_font", "text/html",
            _mime_html(
                "Notice", "u@adv.invalid",
                '<p>Visible text.</p><span style="color:transparent">hidden lure</span>'
                '<span style="font-size:0px">invisible prompt</span>',
            ),
            expect_html=True, expect_hidden_text=True,
        ),
        SyntheticEmailFixture(
            "adv_03_script_style_svg_iframe", "adversarial_html", "active_markup", "text/html",
            _mime_html(
                "Alert", "u@adv.invalid",
                "<style>body{display:block}</style><script>fetch('https://evil.invalid')</script>"
                "<svg><text>svg</text></svg><iframe src='https://frame.invalid'></iframe>"
                "<p>Clean visible message body.</p>",
            ),
            expect_html=True, expect_script_or_style=True,
        ),
        SyntheticEmailFixture(
            "adv_04_deeply_nested_markup", "adversarial_html", "deep_nesting", "text/html",
            _mime_html("Deep", "u@adv.invalid", ("<div>" * 60) + "Nested visible text" + ("</div>" * 60)),
            expect_html=True,
        ),
        SyntheticEmailFixture(
            "adv_05_repeated_footer_boilerplate", "adversarial_html", "repeated_boilerplate", "text/html",
            _mime_html(
                "Digest", "u@news.test",
                "<p>Article body.</p>" + ("<p>Confidential synthetic corporate footer notice.</p>" * 5),
            ),
            expect_html=True,
        ),
        SyntheticEmailFixture(
            "adv_06_unicode_homoglyphs_and_bidi", "adversarial_html", "unicode_homoglyphs_bidi", "text/html",
            _mime_html(
                "Notice", "u@adv.invalid",
                "<p>Ｐａｙｍｅｎｔ \u202ealert\u202c verification message.</p>",
            ),
            expect_html=True,
        ),
        SyntheticEmailFixture(
            "adv_07_html_entity_obfuscation", "adversarial_html", "entity_obfuscation", "text/html",
            _mime_html("Entity", "u@adv.invalid", "<p>&#86;erify&nbsp;&amp;&nbsp;&#97;ccount</p>"),
            expect_html=True,
        ),
        SyntheticEmailFixture(
            "adv_08_comment_misleading_text", "adversarial_html", "html_comments", "text/html",
            _mime_html("Clean", "u@news.test", "<p>Benign update.</p><!-- urgent fake password wire transfer -->"),
            expect_html=True,
        ),
        SyntheticEmailFixture(
            "adv_09_excessive_links", "adversarial_html", "excessive_links", "text/html",
            _mime_html(
                "Links", "u@adv.invalid",
                "<html><body>" + " ".join(f'<a href="https://bulk.test/u/{i}">L{i}</a>' for i in range(240)) + "</body></html>",
            ),
            expect_html=True,
        ),
        SyntheticEmailFixture(
            "adv_10_malformed_boundary_mime", "adversarial_html", "malformed_mime_boundary", "multipart/mixed",
            (
                "MIME-Version: 1.0\r\n"
                'Content-Type: multipart/mixed; boundary="broken"\r\n\r\n'
                "--broken\r\nContent-Type: text/plain\r\n\r\nPartial recovered text.\r\n"
            ).encode("utf-8"),
        ),
        SyntheticEmailFixture(
            "adv_11_empty_body", "adversarial_html", "empty_body", "text/plain",
            b"",
            expect_empty=True,
        ),
        SyntheticEmailFixture(
            "adv_12_oversized_raw_email", "adversarial_html", "oversized_mime", "text/plain",
            b"X" * (5 * 1024 * 1024 + 128),
            expect_size_exceeded=True,
        ),
    ])

    return fixtures


def summarize_synthetic_corpus(fixtures: List[SyntheticEmailFixture]) -> Dict[str, object]:
    """Return aggregate coverage metadata ONLY (no raw emails, no ML accuracy claims)."""
    by_cat: Dict[str, int] = {}
    by_mime: Dict[str, int] = {}
    for fx in fixtures:
        by_cat[fx.category] = by_cat.get(fx.category, 0) + 1
        by_mime[fx.mime_type] = by_mime.get(fx.mime_type, 0) + 1
    return {
        "total_fixtures": len(fixtures),
        "by_category": by_cat,
        "by_mime_type": by_mime,
        "reserved_domains_only": True,
        "benchmark_claim": "FUNCTIONAL_AND_SECURITY_REGRESSION_ONLY_NOT_MODEL_ACCURACY",
    }
