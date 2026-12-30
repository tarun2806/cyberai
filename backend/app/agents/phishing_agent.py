import asyncio
import hashlib
import json
import os
from pathlib import Path
import pandas as pd
from .base_agent import BaseAgent
from ..model_loader import ModelLoader
from ..config.loader import get_config

_REPO_ROOT = Path(__file__).resolve().parents[3]
_CORE8_DIR = _REPO_ROOT / "artifacts" / "models" / "phishing_url"
_CORE8_MANIFEST = _CORE8_DIR / "model_manifest.json"
_CORE8_COLS = [
    "url_length",
    "digit_count",
    "special_count",
    "has_at",
    "has_dash",
    "has_dot",
    "has_double_slash",
    "entropy",
]
# Code-pinned SHA-256 for the production-default Core-8 artifacts. The
# model_manifest.json is self-referential (it carries the hashes it is
# verified against), so these constants are the actual trust root — same
# pattern as the PhreshPhish Lex-20 candidate below.
_CORE8_EXPECTED_SHA256 = {
    "phishing_url_core8_lgbm_v1.txt": "b4e5709012e773758e15dd83f1ce37ccf4b8952c6e3907c4a8e645ad5ab0f317",
    "phishing_url_core8_scaler_v1.joblib": "2f48c0e710d016e67459365f5be7bca2418a06812a43d3d6e9808966656055e6",
}


_LEX20_DIR = _REPO_ROOT / "artifacts" / "training_candidates" / "phishing_url_phreshphish"
_LEX20_MODEL_NAME = "cand_phreshphish_lex20_lgbm.txt"
_LEX20_SCALER_NAME = "cand_phreshphish_lex20_scaler.joblib"
_LEX20_EXPECTED_SHA256 = {
    _LEX20_MODEL_NAME: "254c86c17f8f1b3520c55248835dc8eb1edf5c84f0e604a884704a20b68f9767",
    _LEX20_SCALER_NAME: "529d4508ec37db2345832eb5c8047f5fa9521be94e9940c1811c022e2cd62956",
}
_LEX20_COLS = [
    "url_length",
    "host_length",
    "path_length",
    "query_length",
    "is_https",
    "digit_count",
    "digit_ratio",
    "special_count",
    "special_ratio",
    "has_at",
    "dash_count",
    "underscore_count",
    "dot_count",
    "slash_count",
    "query_param_count",
    "subdomain_depth",
    "is_ip_host",
    "has_punycode",
    "url_entropy",
    "host_entropy",
]
_LEX20_THRESHOLD = 0.78


def _check_authorization_gate(track_id: str) -> str:
    """Read frozen authorization_gates.json status for a candidate track (fail-closed)."""
    gates_path = _REPO_ROOT / "artifacts" / "training_candidates" / "authorization_gates.json"
    if not gates_path.is_file():
        return "BLOCKED"
    try:
        data = json.loads(gates_path.read_text(encoding="utf-8"))
        for track in data.get("tracks", []):
            if track.get("track_id") == track_id:
                return str(track.get("status", "BLOCKED")).upper()
    except Exception:
        return "BLOCKED"
    return "BLOCKED"


def _load_lex20_lgbm():
    """Verify authorization gate + SHA-256 and load opt-in PhreshPhish Lex-20 LightGBM booster + scaler."""
    import joblib
    import lightgbm as lgb

    gate_status = _check_authorization_gate("PHISHING_URL_URL_BIAS_01")
    if gate_status == "BLOCKED":
        return None, None, None

    model_path = _LEX20_DIR / _LEX20_MODEL_NAME
    scaler_path = _LEX20_DIR / _LEX20_SCALER_NAME
    if not model_path.is_file() or not scaler_path.is_file():
        return None, None, None
    if hashlib.sha256(model_path.read_bytes()).hexdigest() != _LEX20_EXPECTED_SHA256[_LEX20_MODEL_NAME]:
        return None, None, None
    if hashlib.sha256(scaler_path.read_bytes()).hexdigest() != _LEX20_EXPECTED_SHA256[_LEX20_SCALER_NAME]:
        return None, None, None
    booster = lgb.Booster(model_file=str(model_path))
    scaler = joblib.load(scaler_path)
    return booster, scaler, _LEX20_THRESHOLD


def _load_core8_lgbm():
    """Verify SHA-256 and load native Core-8 LightGBM booster + scaler (fail-closed)."""
    import joblib
    import lightgbm as lgb

    if not _CORE8_MANIFEST.exists():
        return None, None, None
    manifest = json.loads(_CORE8_MANIFEST.read_text())
    hashes = {a["name"]: a["sha256"] for a in manifest.get("artifacts", [])}
    model_name = "phishing_url_core8_lgbm_v1.txt"
    scaler_name = "phishing_url_core8_scaler_v1.joblib"
    model_path = _CORE8_DIR / model_name
    scaler_path = _CORE8_DIR / scaler_name
    if not model_path.exists() or not scaler_path.exists():
        return None, None, None
    # Both the manifest entry AND the code-pinned hash must match; a tampered
    # manifest+artifact pair cannot pass on its own say-so.
    for path, name in ((model_path, model_name), (scaler_path, scaler_name)):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != hashes.get(name) or digest != _CORE8_EXPECTED_SHA256.get(name):
            return None, None, None
    booster = lgb.Booster(model_file=str(model_path))
    scaler = joblib.load(scaler_path)
    threshold = float(
        manifest.get("evaluation", {})
        .get("core8_lightgbm", {})
        .get("val_selected_threshold_fpr_le_2pct", 0.69)
    )
    return booster, scaler, threshold


class PhishingAgent(BaseAgent):
    def __init__(self):
        super().__init__("PhishingAgent")
        self.loader = ModelLoader()
        self.config = get_config()
        self.priority = self.config.get('models', 'model_priority', {}).get('phishing_url', {})
        self.email_priority = self.config.get('models', 'model_priority', {}).get('phishing_email', {})
        # PHISHING_URL_MODEL_VERSION selects the URL scoring path.
        # Production default is core8_lgbm_v1 (SHA-256 pinned, fail-closed).
        # Candidate phreshphish_lex20_v1 under artifacts/training_candidates/ requires
        # BOTH PHISHING_URL_MODEL_VERSION=phreshphish_lex20_v1 AND explicit
        # PHISHING_URL_ALLOW_CANDIDATE_MODELS=1 — never silently defaulted.
        # Rollback option: PHISHING_URL_MODEL_VERSION=legacy_v2.
        pref = os.getenv("PHISHING_URL_MODEL_VERSION", "core8_lgbm_v1").strip()
        allow_candidates = os.getenv("PHISHING_URL_ALLOW_CANDIDATE_MODELS", "").strip().lower() in ("1", "true", "yes")
        if pref == "phreshphish_lex20_v1" and not allow_candidates:
            self.logger.warning(
                "[Governance] Candidate model phreshphish_lex20_v1 requested without "
                "PHISHING_URL_ALLOW_CANDIDATE_MODELS=1; blocking candidate load and using core8_lgbm_v1."
            )
            pref = "core8_lgbm_v1"
        elif pref not in ("phreshphish_lex20_v1", "core8_lgbm_v1", "legacy_v2"):
            self.logger.warning(
                "[Fail-Closed] Unknown PHISHING_URL_MODEL_VERSION %r; falling back to core8_lgbm_v1.",
                pref,
            )
            pref = "core8_lgbm_v1"
        self._url_model_pref = pref
        self._core8_booster = None
        self._core8_scaler = None
        self._core8_threshold = 0.69
        self._core8_checked = False
        self._lex20_booster = None
        self._lex20_scaler = None
        self._lex20_threshold = _LEX20_THRESHOLD
        self._lex20_checked = False

    def _extract_lex20_features(self, url: str) -> dict:
        """Pure-lexical 20-feature extraction matching cand_phreshphish_lex20_lgbm."""
        import ipaddress
        from urllib.parse import urlparse

        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().strip(".")
        path = parsed.path or ""
        query = parsed.query or ""
        ulen = max(len(url), 1)
        digits = sum(ch.isdigit() for ch in url)
        specials = sum(not ch.isalnum() for ch in url)
        parts = [p for p in host.split(".") if p]
        try:
            ipaddress.ip_address(host.strip("[]"))
            is_ip = 1.0
        except ValueError:
            is_ip = 0.0
        return {
            "url_length": float(len(url)),
            "host_length": float(len(host)),
            "path_length": float(len(path)),
            "query_length": float(len(query)),
            "is_https": float(parsed.scheme.lower() == "https"),
            "digit_count": float(digits),
            "digit_ratio": float(digits / ulen),
            "special_count": float(specials),
            "special_ratio": float(specials / ulen),
            "has_at": float("@" in url),
            "dash_count": float(url.count("-")),
            "underscore_count": float(url.count("_")),
            "dot_count": float(url.count(".")),
            "slash_count": float(url.count("/")),
            "query_param_count": float(query.count("&") + (1 if query else 0)),
            "subdomain_depth": float(max(len(parts) - 2, 0)),
            "is_ip_host": is_ip,
            "has_punycode": float("xn--" in host),
            "url_entropy": float(self._calculate_entropy(url)),
            "host_entropy": float(self._calculate_entropy(host)),
        }

    def _extract_url_features(self, url: str):
        """Canonical binary-flag lexical feature extraction matching phishing_url_scaler_v2."""
        return {
            'url_length': len(url),
            'digit_count': sum(c.isdigit() for c in url),
            'special_count': sum(not c.isalnum() for c in url),
            'has_at': int('@' in url),
            'has_dash': int('-' in url),
            'has_dot': int('.' in url),
            'has_double_slash': int('//' in url),
            'entropy': self._calculate_entropy(url)
        }

    def _calculate_entropy(self, text):
        import math
        from collections import Counter
        if not text: return 0
        length = len(text)
        counts = Counter(text)
        return -sum((count/length) * math.log2(count/length) for count in counts.values())

    def observe(self, raw_data: dict):
        """Normalizes URL and Email data for the deciding phase (never fabricate empty strings)."""
        if not isinstance(raw_data, dict):
            return {"url_features": None, "email_text": None, "raw_url": None, "invalid_url": False, "invalid_email": False}
        url = raw_data.get('url')
        email_text = raw_data.get('email_text')

        invalid_url = url is not None and (not isinstance(url, str) or not url.strip())
        invalid_email = email_text is not None and (not isinstance(email_text, str) or not email_text.strip())

        clean_url = url.strip() if isinstance(url, str) and url.strip() else None
        clean_email = email_text.strip() if isinstance(email_text, str) and email_text.strip() else None

        return {
            "url_features": self._extract_url_features(clean_url) if clean_url else None,
            "email_text": clean_email,
            "raw_url": clean_url,
            "invalid_url": invalid_url,
            "invalid_email": invalid_email,
        }

    async def decide(self, features: dict) -> dict:
        """Runs URL and/or Email phishing models with fail-closed unavailable semantics."""
        results = {
            "url_threat": None,
            "email_threat": None,
            "confidence": None,
            "version": "v2",
            "status": "invalid_input",
        }

        has_url = bool(isinstance(features, dict) and features.get('url_features'))
        has_email = bool(isinstance(features, dict) and features.get('email_text'))

        if not has_url and not has_email:
            results["explanation_reason"] = "MISSING_PHISHING_INPUT"
            return results

        valid_scores = []
        any_degraded = False

        # 1. URL Analysis (canonical 0=legitimate, 1=phishing)
        url_threshold = 0.5
        if has_url:
            raw_url = features.get("raw_url") or ""
            scheme_present = raw_url.lower().startswith(("http://", "https://"))
            use_lex20 = self._url_model_pref == "phreshphish_lex20_v1"
            use_core8 = self._url_model_pref == "core8_lgbm_v1"
            if use_lex20 and not self._lex20_checked:
                self._lex20_checked = True
                try:
                    self._lex20_booster, self._lex20_scaler, thr = await asyncio.to_thread(_load_lex20_lgbm)
                    if thr is not None:
                        self._lex20_threshold = thr
                except Exception as exc:
                    self.logger.error("[Fail-Closed] PhreshPhish Lex-20 load error: %s", type(exc).__name__)
                    self._lex20_booster, self._lex20_scaler = None, None

            if use_core8 and not self._core8_checked:
                self._core8_checked = True
                try:
                    self._core8_booster, self._core8_scaler, thr = await asyncio.to_thread(_load_core8_lgbm)
                    if thr is not None:
                        self._core8_threshold = thr
                except Exception as exc:
                    self.logger.error("[Fail-Closed] Core-8 LightGBM load error: %s", type(exc).__name__)
                    self._core8_booster, self._core8_scaler = None, None

            if use_lex20:
                if self._lex20_booster is None or self._lex20_scaler is None:
                    self.logger.error("[Fail-Suspicious] PhreshPhish Lex-20 model or scaler unavailable/hash-mismatch.")
                    any_degraded = True
                    results["model_version"] = "phreshphish_lex20_v1"
                    results["explanation_reason"] = "MODEL_FAILURE_FALLBACK"
                elif not scheme_present:
                    results["url_scheme_warning"] = "SCHEME_LESS_URL_INPUT"
                    results["model_version"] = "phreshphish_lex20_v1"
                    results["version"] = "phreshphish_lex20_v1"
                    results["status"] = "INSUFFICIENT_EVIDENCE"
                    results["explanation_reason"] = "SCHEME_LESS_URL_INPUT:explicit_http_scheme_required"
                    return results
                else:
                    lex_feats = self._extract_lex20_features(raw_url)
                    feat_df = pd.DataFrame([lex_feats], columns=_LEX20_COLS)
                    p_score = await asyncio.to_thread(
                        lambda: float(self._lex20_booster.predict(self._lex20_scaler.transform(feat_df))[0])
                    )
                    results["url_threat"] = p_score
                    results["confidence"] = abs(p_score - 0.5) * 2
                    results["version"] = "phreshphish_lex20_v1"
                    results["model_version"] = "phreshphish_lex20_v1"
                    results["url_threshold"] = self._lex20_threshold
                    url_threshold = self._lex20_threshold
                    valid_scores.append(p_score)
            elif use_core8 and self._core8_booster is not None and self._core8_scaler is not None:
                missing_cols = [k for k in _CORE8_COLS if k not in features['url_features']]
                if missing_cols:
                    self.logger.warning("[Fail-Closed] Missing required URL features: %s", missing_cols)
                    results["status"] = "INSUFFICIENT_EVIDENCE"
                    results["explanation_reason"] = f"MISSING_REQUIRED_FEATURE:{','.join(missing_cols)}"
                    return results
                if not scheme_present:
                    # 100% of PhiUSIIL training URLs have an explicit http(s):// scheme
                    # (has_double_slash == 1). Scoring scheme-less strings is out-of-distribution
                    # and can emit false 0.999+ phishing scores; fail explicitly instead.
                    results["url_scheme_warning"] = "SCHEME_LESS_URL_INPUT"
                    results["model_version"] = "core8_lgbm_v1"
                    results["version"] = "core8_lgbm_v1"
                    results["status"] = "INSUFFICIENT_EVIDENCE"
                    results["explanation_reason"] = "SCHEME_LESS_URL_INPUT:explicit_http_scheme_required"
                    return results
                ordered_feats = {k: features['url_features'][k] for k in _CORE8_COLS}
                feat_df = pd.DataFrame([ordered_feats], columns=_CORE8_COLS)
                p_score = await asyncio.to_thread(
                    lambda: float(self._core8_booster.predict(self._core8_scaler.transform(feat_df))[0])
                )
                results["url_threat"] = p_score
                results["confidence"] = abs(p_score - 0.5) * 2
                results["version"] = "core8_lgbm_v1"
                results["model_version"] = "core8_lgbm_v1"
                results["url_threshold"] = self._core8_threshold
                url_threshold = self._core8_threshold
                valid_scores.append(p_score)
            elif use_core8:
                # Fail closed: NEVER silently downgrade to legacy_v2 (inverted-label
                # XGBoost baseline, AUC=0.1399 / FPR=95.71% on modern data).
                # legacy_v2 remains strictly opt-in via PHISHING_URL_MODEL_VERSION=legacy_v2.
                self.logger.error(
                    "[Fail-Closed] core8_lgbm_v1 selected but artifacts unavailable or failed "
                    "SHA-256 verification; refusing to downgrade to legacy_v2."
                )
                any_degraded = True
                results["model_version"] = "core8_lgbm_v1"
                results["explanation_reason"] = "CORE8_MODEL_UNAVAILABLE_FAIL_CLOSED"
            else:
                # Explicit rollback path only (PHISHING_URL_MODEL_VERSION=legacy_v2)
                model = self.loader.get_model(self.priority.get('primary', "phishing_url_v2"))
                scaler = self.loader.get_model("phishing_url_scaler_v2")
                if model and scaler:
                    expected_cols = list(scaler.feature_names_in_) if hasattr(scaler, 'feature_names_in_') else list(features['url_features'].keys())
                    missing_cols = [k for k in expected_cols if k not in features['url_features']]
                    if missing_cols:
                        self.logger.warning("[Fail-Closed] Missing required URL features: %s", missing_cols)
                        results["status"] = "INSUFFICIENT_EVIDENCE"
                        results["explanation_reason"] = f"MISSING_REQUIRED_FEATURE:{','.join(missing_cols)}"
                        return results
                    ordered_feats = {k: features['url_features'][k] for k in expected_cols}
                    feat_df = pd.DataFrame([ordered_feats], columns=expected_cols)
                    p_score = await asyncio.to_thread(
                        lambda: float(model.predict_proba(scaler.transform(feat_df))[0][1])
                    )
                    results["url_threat"] = p_score
                    results["confidence"] = abs(p_score - 0.5) * 2
                    results["model_version"] = "legacy_v2"
                    valid_scores.append(p_score)
                else:
                    self.logger.error("[Fail-Suspicious] URL Phishing model or scaler missing.")
                    any_degraded = True
                    results["explanation_reason"] = "MODEL_FAILURE_FALLBACK"

        # 2. Email Analysis
        email_insufficient = False
        if has_email:
            tfidf = self.loader.get_model("phishing_email_tfidf_v2")
            model = self.loader.get_model(self.email_priority.get('primary', "phishing_email_v2"))
            if model and tfidf:
                vect = await asyncio.to_thread(tfidf.transform, [features['email_text'].lower()])
                if getattr(vect, "nnz", 1) == 0:
                    # Fail closed: never classify an all-zero TF-IDF vector from constant intercept.
                    email_insufficient = True
                    results["explanation_reason"] = "INSUFFICIENT_EMAIL_FEATURES:zero_tfidf_vector"
                    results["email_zero_vector"] = True
                else:
                    p_score = await asyncio.to_thread(
                        lambda: float(model.predict_proba(vect)[0][1])
                    )
                    results["email_threat"] = p_score
                    results["email_threshold"] = 0.50
                    email_conf = abs(p_score - 0.5) * 2
                    results["confidence"] = max(results["confidence"] or 0.0, email_conf)
                    valid_scores.append(p_score)
            else:
                self.logger.error("[Fail-Suspicious] Email Phishing artifacts missing.")
                any_degraded = True
                results["explanation_reason"] = "MODEL_FAILURE_FALLBACK"

        if any_degraded and not valid_scores:
            results["status"] = "FAIL_SUSPICIOUS"
        elif email_insufficient and not valid_scores:
            results["status"] = "INSUFFICIENT_EVIDENCE"
        elif any_degraded or email_insufficient:
            results["status"] = "PARTIAL_ANALYSIS"
        elif (results.get("url_threat") is not None and results["url_threat"] >= url_threshold) or (
            results.get("email_threat") is not None and results["email_threat"] >= 0.5
        ):
            results["status"] = "MALICIOUS"
        else:
            results["status"] = "CLEAN"

        return results

    def act(self, decision: dict) -> dict:
        """Autonomous Mitigation: separate URL and email thresholds matching decide()."""
        url_score = decision.get("url_threat")
        email_score = decision.get("email_threat")
        valid_url = isinstance(url_score, (int, float)) and not isinstance(url_score, bool)
        valid_email = isinstance(email_score, (int, float)) and not isinstance(email_score, bool)
        if decision.get("status") in ("invalid_input", "FAIL_SUSPICIOUS", "INSUFFICIENT_EVIDENCE") or (not valid_url and not valid_email):
            return {"action": "NO_ACTION_INVALID_INPUT", "threat_level": None}

        url_thr = decision.get("url_threshold")
        if not isinstance(url_thr, (int, float)) or isinstance(url_thr, bool):
            url_thr = 0.69 if decision.get("model_version") == "core8_lgbm_v1" else 0.70
        email_thr = decision.get("email_threshold")
        if not isinstance(email_thr, (int, float)) or isinstance(email_thr, bool):
            email_thr = 0.50

        max_threat = max([v for v, ok in ((url_score, valid_url), (email_score, valid_email)) if ok])
        url_triggered = valid_url and url_score >= url_thr
        email_triggered = valid_email and email_score >= email_thr

        action = "MONITOR"
        if max_threat > 0.90:
            action = "QUARANTINE_AND_BLOCK"
        elif url_triggered or email_triggered:
            action = "ALERT_USER"

        self.logger.info(f"[!] Autonomous Action: {action} (Threat: {max_threat:.2f})")
        return {"action": action, "threat_level": max_threat}

    def record_feedback(self, feedback: dict):
        """STRICT AUDIT NOTE: This agent is STATIC and does NOT learn online."""
        pass
