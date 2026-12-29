"""Evidence-aware phishing email decision engine (isolated advisory/shadow module).

STRICT SECURITY & HONESTY PRINCIPLES:
- Distinguishes:
  1. Model suspicion (uncalibrated/calibrated probability from TF-IDF classifier)
  2. Verified security evidence (auth failures, sender/reply-to/display/URL mismatches, IP URL, URL model risk)
  3. Insufficient evidence (missing probability, zero-vector, NaN/Inf/out-of-range, malformed input)
  4. Confirmed findings (ONLY when explicitly analyst/SOC verified — never from automated inference alone)
- Missing metadata (SPF/DKIM/DMARC, headers) remains UNKNOWN, NEVER treated as failure.
- High model probability alone NEVER becomes a confirmed malicious finding or HIGH_CONFIDENCE_PHISHING
  without at least one independent corroborating security signal.
- Contradictory strong passing authentication holds high-probability model suspicion at
  SUSPICIOUS_REVIEW rather than escalating or silently suppressing.
- Weak text-only heuristics (urgency/financial/marketing keywords) never independently escalate
  a low-risk email or override contradictory evidence.
- Zero raw email content or sender PII is stored in decision outputs.
- Does NOT mutate production PhishingAgent verdicts, thresholds, API contracts, or SOAR actions.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Literal, Optional

from .email_intelligence import EmailIntelligenceExplanation

DecisionClass = Literal[
    "INSUFFICIENT_EVIDENCE",
    "LOW_RISK",
    "SUSPICIOUS_REVIEW",
    "HIGH_CONFIDENCE_PHISHING",
    "CONFIRMED_FINDING",
]

RecommendedAction = Literal[
    "NO_ACTION_INVALID_INPUT",
    "MONITOR",
    "ANALYST_REVIEW",
    "ESCALATE_FOR_VERIFICATION",
    "QUARANTINE_APPROVED",
]


@dataclass(frozen=True)
class DecisionThresholds:
    """Validation-derived operating points (never tuned on final test set).

    Defaults correspond to the Phase 11 chronological MeAJOR validation sweep
    (2005 validation split, verified on 2006-2007 holdout).
    """

    low_risk_ceiling: float = 0.18
    review_threshold: float = 0.43
    high_confidence_threshold: float = 0.52
    url_risk_corroboration_threshold: float = 0.69


@dataclass(frozen=True)
class EmailDecisionResult:
    decision_class: DecisionClass
    recommended_action: RecommendedAction
    automated_action_eligible: bool
    model_version: str
    model_probability: Optional[float]
    url_risk_score: Optional[float]
    evidence_availability: str
    authentication_status: str
    corroborating_signals: List[str] = field(default_factory=list)
    weak_heuristic_signals: List[str] = field(default_factory=list)
    contradictory_evidence: List[str] = field(default_factory=list)
    missing_metadata: List[str] = field(default_factory=list)
    rationale: str = ""
    disclaimer: str = (
        "Model probability is suspicion evidence only; autonomous confirmation requires "
        "verified corroboration or explicit analyst review."
    )


def _valid_prob(value: Optional[float]) -> Optional[float]:
    """Return finite float in [0.0, 1.0], or None for missing/bool/NaN/Inf/out-of-range."""
    if value is None or isinstance(value, bool):
        return None
    if not isinstance(value, (int, float)):
        return None
    f = float(value)
    if not math.isfinite(f) or f < 0.0 or f > 1.0:
        return None
    return f


def evaluate_email_decision(
    *,
    model_probability: Optional[float],
    zero_vector: bool = False,
    is_image_only: bool = False,
    hidden_text_detected: bool = False,
    intelligence: Optional[EmailIntelligenceExplanation] = None,
    url_risk_score: Optional[float] = None,
    url_status: Optional[str] = None,
    analyst_verified: bool = False,
    model_version: str = "tfidf_logreg_w12",
    thresholds: Optional[DecisionThresholds] = None,
) -> EmailDecisionResult:
    """Combine model probability with structural, auth, and URL evidence safely."""
    thr = thresholds or DecisionThresholds()

    # 1. Explicit analyst confirmation supersedes automated advisory scoring
    prob = None if (zero_vector or is_image_only) else _valid_prob(model_probability)
    url_prob = _valid_prob(url_risk_score)

    auth_status = intelligence.authentication_status if intelligence is not None else "UNKNOWN_NOT_PROVIDED"
    missing_meta: List[str] = list(intelligence.missing_metadata) if intelligence is not None else [
        "sender_or_reply_to",
        "display_name",
        "spf_dkim_dmarc",
    ]
    if url_prob is None:
        missing_meta.append("url_risk_score")

    corroborating: List[str] = []
    weak_heuristics: List[str] = []
    contradictory: List[str] = []

    if intelligence is not None:
        feats = intelligence.features
        # Strong independent / structural corroboration signals
        if feats.auth_failure_count is not None and feats.auth_failure_count > 0:
            corroborating.append(f"auth_failures:{feats.auth_failure_count}")
        if feats.sender_reply_to_mismatch == 1:
            corroborating.append("sender_reply_to_domain_mismatch")
        if feats.display_name_domain_mismatch == 1:
            corroborating.append("display_name_domain_mismatch")
        if feats.url_sender_domain_mismatch == 1:
            corroborating.append("url_sender_domain_mismatch")
        if feats.has_ip_url == 1:
            corroborating.append("ip_literal_url")

        # Weak text-only heuristics (supporting context only, never conclusive)
        if feats.urgency_indicator_count > 0:
            weak_heuristics.append(f"urgency_terms:{feats.urgency_indicator_count}")
        if feats.credential_request_count > 0:
            weak_heuristics.append(f"credential_terms:{feats.credential_request_count}")
        if feats.financial_impersonation_count > 0:
            weak_heuristics.append(f"financial_terms:{feats.financial_impersonation_count}")
        if feats.attachment_reference_count > 0:
            weak_heuristics.append(f"attachment_refs:{feats.attachment_reference_count}")
        if feats.redirect_language_count > 0:
            weak_heuristics.append(f"redirect_language:{feats.redirect_language_count}")
        if feats.html_markup_present:
            weak_heuristics.append("html_markup_present")

        # Strong contradictory evidence (auth pass + zero identity/domain mismatches)
        if (
            auth_status == "AUTH_PASS_OR_NEUTRAL"
            and feats.sender_reply_to_mismatch in (0, None)
            and feats.display_name_domain_mismatch in (0, None)
            and feats.url_sender_domain_mismatch in (0, None)
            and feats.has_ip_url == 0
        ):
            contradictory.append("auth_pass_no_identity_mismatch")

    if hidden_text_detected:
        weak_heuristics.append("hidden_html_text_detected")

    if url_prob is not None and url_prob >= thr.url_risk_corroboration_threshold:
        corroborating.append("high_url_risk_score")
    elif url_status == "MALICIOUS" and url_prob is not None:
        corroborating.append("url_verdict_malicious")

    # Evidence availability classification
    if prob is None:
        availability = "UNAVAILABLE"
    elif corroborating or auth_status != "UNKNOWN_NOT_PROVIDED" or url_prob is not None:
        availability = "COMPLETE_OR_CORROBORATED"
    else:
        availability = "MODEL_ONLY_LIMITED_METADATA"

    if analyst_verified:
        return EmailDecisionResult(
            decision_class="CONFIRMED_FINDING",
            recommended_action="QUARANTINE_APPROVED",
            automated_action_eligible=False,
            model_version=model_version,
            model_probability=prob,
            url_risk_score=url_prob,
            evidence_availability=availability,
            authentication_status=auth_status,
            corroborating_signals=corroborating,
            weak_heuristic_signals=weak_heuristics,
            contradictory_evidence=contradictory,
            missing_metadata=missing_meta,
            rationale="Explicit analyst verification recorded.",
        )

    # 2. Fail closed on missing / invalid / zero-vector / image-only model output
    if prob is None:
        reason = (
            "Image-only email body lacks sufficient visible text for classification."
            if is_image_only
            else (
                "Zero TF-IDF vector; insufficient lexical features for classification."
                if zero_vector
                else "Missing or malformed model probability; refusing to emit CLEAN."
            )
        )
        return EmailDecisionResult(
            decision_class="INSUFFICIENT_EVIDENCE",
            recommended_action="NO_ACTION_INVALID_INPUT",
            automated_action_eligible=False,
            model_version=model_version,
            model_probability=None,
            url_risk_score=url_prob,
            evidence_availability="UNAVAILABLE",
            authentication_status=auth_status,
            corroborating_signals=corroborating,
            weak_heuristic_signals=weak_heuristics,
            contradictory_evidence=contradictory,
            missing_metadata=missing_meta,
            rationale=reason,
        )

    # 3. High model suspicion: require independent corroboration AND no strong contradiction
    if prob >= thr.high_confidence_threshold:
        if corroborating and not contradictory:
            return EmailDecisionResult(
                decision_class="HIGH_CONFIDENCE_PHISHING",
                recommended_action="ESCALATE_FOR_VERIFICATION",
                automated_action_eligible=False,
                model_version=model_version,
                model_probability=prob,
                url_risk_score=url_prob,
                evidence_availability=availability,
                authentication_status=auth_status,
                corroborating_signals=corroborating,
                weak_heuristic_signals=weak_heuristics,
                contradictory_evidence=contradictory,
                missing_metadata=missing_meta,
                rationale=(
                    "High model probability corroborated by independent security signals; "
                    "still requires verification before confirmation."
                ),
            )
        if contradictory:
            return EmailDecisionResult(
                decision_class="SUSPICIOUS_REVIEW",
                recommended_action="ANALYST_REVIEW",
                automated_action_eligible=False,
                model_version=model_version,
                model_probability=prob,
                url_risk_score=url_prob,
                evidence_availability=availability,
                authentication_status=auth_status,
                corroborating_signals=corroborating,
                weak_heuristic_signals=weak_heuristics,
                contradictory_evidence=contradictory,
                missing_metadata=missing_meta,
                rationale=(
                    "High model probability conflicts with passing authentication and consistent "
                    "identity metadata; held for analyst review."
                ),
            )
        return EmailDecisionResult(
            decision_class="SUSPICIOUS_REVIEW",
            recommended_action="ANALYST_REVIEW",
            automated_action_eligible=False,
            model_version=model_version,
            model_probability=prob,
            url_risk_score=url_prob,
            evidence_availability=availability,
            authentication_status=auth_status,
            corroborating_signals=corroborating,
            weak_heuristic_signals=weak_heuristics,
            contradictory_evidence=contradictory,
            missing_metadata=missing_meta,
            rationale=(
                "High model probability lacks independent corroborating evidence; "
                "cannot escalate to HIGH_CONFIDENCE_PHISHING from probability alone."
            ),
        )

    # 4. Moderate suspicion or corroborating signals on lower model probability
    if prob >= thr.low_risk_ceiling or corroborating:
        rationale = (
            "Model probability falls in review band."
            if prob >= thr.low_risk_ceiling
            else "Low model probability, but independent security signal warrants review."
        )
        return EmailDecisionResult(
            decision_class="SUSPICIOUS_REVIEW",
            recommended_action="ANALYST_REVIEW",
            automated_action_eligible=False,
            model_version=model_version,
            model_probability=prob,
            url_risk_score=url_prob,
            evidence_availability=availability,
            authentication_status=auth_status,
            corroborating_signals=corroborating,
            weak_heuristic_signals=weak_heuristics,
            contradictory_evidence=contradictory,
            missing_metadata=missing_meta,
            rationale=rationale,
        )

    # 5. Low risk (weak text-only heuristics never escalate a low-probability email)
    return EmailDecisionResult(
        decision_class="LOW_RISK",
        recommended_action="MONITOR",
        automated_action_eligible=False,
        model_version=model_version,
        model_probability=prob,
        url_risk_score=url_prob,
        evidence_availability=availability,
        authentication_status=auth_status,
        corroborating_signals=corroborating,
        weak_heuristic_signals=weak_heuristics,
        contradictory_evidence=contradictory,
        missing_metadata=missing_meta,
        rationale=(
            "Model probability below low-risk ceiling with no independent corroborating "
            "phishing indicators."
        ),
    )
