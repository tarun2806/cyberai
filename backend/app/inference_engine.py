import asyncio
import numpy as np
import pandas as pd
from datetime import datetime
import time
import math
import logging
from typing import Any, Dict
from collections import Counter

from .model_loader import ModelLoader
logger = logging.getLogger(__name__)
from .agents.confidence_agent import ConfidenceAgent
from .agents.orchestration_agent import OrchestrationAgent
from .agents.soc_agent import SOCAgent
from .db.crud import save_threat_event
from .core.xai_engine import ExplainEngine
from .core.state_engine import StateEngine
from .core.temporal_engine import TemporalEngine
from .core.attack_chain_engine import AttackChainEngine
from .core.audit_logger import Auditor
from .core.incident_manager import IncidentManager
from .core.deduplication_engine import DeduplicationEngine

def resolve_estimator_artifact(loaded_artifact: Any) -> Dict[str, Any]:
    """Unwrap dict-packaged artifacts ({'model', 'scaler', 'features'}) safely."""
    if isinstance(loaded_artifact, dict):
        estimator = loaded_artifact.get("model")
        if estimator is None or not hasattr(estimator, "predict_proba"):
            raise ValueError("Fallback artifact dict missing valid estimator under key 'model'")
        return {
            "model": estimator,
            "scaler": loaded_artifact.get("scaler"),
            "features": loaded_artifact.get("features"),
        }
    if loaded_artifact is None or not hasattr(loaded_artifact, "predict_proba"):
        raise ValueError("Loaded artifact does not expose predict_proba")
    return {"model": loaded_artifact, "scaler": None, "features": None}


class InferenceEngine:
    """
    InferenceEngine: Orchestrates raw feature processing, model calls, 
    multi-agent decision fusion, temporal analysis, and autonomous orchestration.
    """
    def __init__(self, mode="live"):
        self.mode = mode
        self.loader = ModelLoader()
        self.confidence_agent = ConfidenceAgent()
        self.orchestration_agent = OrchestrationAgent()
        self.explain_engine = ExplainEngine()
        self.state_engine = StateEngine()
        self.temporal_engine = TemporalEngine()
        self.attack_chain_engine = AttackChainEngine()
        self.soc_agent = SOCAgent(temporal_engine=self.temporal_engine)
        
        # Phase 3D.1: Incident Correlation
        self.incident_manager = IncidentManager()
        self.deduplication_engine = DeduplicationEngine()
        
        # Load model priority configuration
        from .config.loader import get_config
        self.config = get_config()
        self.model_priorities = self.config.get('models', 'model_priority', {})

    def _align_features(self, model, df):
        if 'source_ip' in df.columns:
            df = df.drop(columns=['source_ip'])
        df = df.select_dtypes(include=[np.number])
        if hasattr(model, "feature_names_in_"):
            expected = model.feature_names_in_
            for col in expected:
                if col not in df.columns:
                    df[col] = 0
            return df[expected]
        return df

    def _calculate_entropy(self, text):
        if not text: return 0
        length = len(text)
        counts = Counter(text)
        return -sum((count/length) * math.log2(count/length) for count in counts.values())

    def _encode_url_for_cnn(self, url: str, max_len: int = 200):
        """Char-level encoding for CNN (ASCII mapping)."""
        encoded = [ord(c) for c in url[:max_len]]
        # Pad with zeros
        encoded += [0] * (max_len - len(encoded))
        return np.array([encoded])

    def _get_malware_image(self, features: dict):
        """Simulate byte-image representation from features for CNN."""
        # In a real system, this would be raw bytes -> image
        # Here we reshaped flattened features into a 2D image for the CNN
        vals = list(features.values())[:1024]
        vals += [0.0] * (1024 - len(vals))
        return np.array(vals).reshape(1, 32, 32, 1)

    def _extract_url_features_v2(self, url: str):
        """Canonical binary-flag URL features matching PhishingAgent & phishing_url_scaler_v2."""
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

    def _get_score_with_escalation(self, domain: str, features: Any, features_transform_fn = None) -> Dict[str, Any]:
        """
        Implements Enterprise Mode model selection:
        1. Run PRIMARY model
        2. Check confidence (distance from 0.5)
        3. If confidence < threshold, run SECONDARY model
        4. Return score, confidence, and model used
        """
        priority = self.model_priorities.get(domain, {})
        primary_key = priority.get('primary')
        secondary_key = priority.get('secondary')
        threshold = priority.get('escalation_threshold', 0.80)
        
        model = self.loader.get_model(primary_key)
        if not model:
            # Fallback to any baseline
            for fallback in priority.get('fallback', []):
                model = self.loader.get_model(fallback)
                if model: break
        
        if not model:
            logger.warning(f"[Fail-Suspicious] Model artifact not found for {domain}. Triggering safety fallback.")
            return {
                "score": None,
                "confidence": None,
                "model": "NONE",
                "explanation": "MODEL_FAILURE_FALLBACK",
                "status": "FAIL_SUSPICIOUS"
            }

        try:
            # Prepare data
            if features_transform_fn:
                feat_df = features_transform_fn(features)
            elif isinstance(features, dict):
                feat_df = self._align_features(model, pd.DataFrame([features]))
            else:
                feat_df = features

            # Primary Inference
            probs = model.predict_proba(feat_df)[0]
            score = float(probs[1])
            confidence = abs(score - 0.5) * 2  # 0 to 1 confidence
            model_used = primary_key

            # Escalation Logic
            if confidence < (1.0 - threshold) and secondary_key:
                secondary_artifact = self.loader.get_model(secondary_key)
                if secondary_artifact is not None:
                    logger.info(f"[Escalation] Low confidence ({confidence:.2f}) for {domain} primary. Running secondary {secondary_key}...")
                    resolved = resolve_estimator_artifact(secondary_artifact)
                    sec_model = resolved["model"]
                    sec_scaler = resolved["scaler"]
                    sec_features = resolved["features"]
                    sec_input = feat_df
                    if sec_features:
                        if isinstance(features, dict):
                            missing = [f for f in sec_features if f not in features]
                            if missing:
                                raise ValueError(f"Missing required fallback features: {missing}")
                            sec_input = pd.DataFrame([{f: features[f] for f in sec_features}], columns=sec_features)
                        elif hasattr(feat_df, "columns"):
                            missing = [f for f in sec_features if f not in feat_df.columns]
                            if missing:
                                raise ValueError(f"Missing required fallback features: {missing}")
                            sec_input = feat_df[list(sec_features)]
                    if sec_scaler is not None:
                        sec_input = sec_scaler.transform(sec_input)
                    s_probs = sec_model.predict_proba(sec_input)[0]
                    s_score = float(s_probs[1])
                    # Ensemble approach: weight primary and secondary
                    score = (score * 0.4) + (s_score * 0.6)
                    confidence = abs(score - 0.5) * 2
                    model_used = f"{primary_key}+{secondary_key}"

            return {"score": score, "confidence": confidence, "model": model_used}
            
        except Exception as e:
            logger.error(f"[Fail-Suspicious] CRITICAL: Inference error in {domain}: {e}")
            return {
                "score": None,
                "confidence": None,
                "model": "ERROR",
                "explanation": "MODEL_FAILURE_FALLBACK",
                "status": "FAIL_SUSPICIOUS"
            }

    async def analyze_event(self, request_data, audit_metadata: dict = None, db: Any = None, shadow_mode: bool = False):
        """
        Executes the SOC inference flow.
        Models -> Agents -> Temporal -> Orchestration -> XAI
        
        shadow_mode: If True, disables side-effects (DB write, State Update, Temporal History)
        """
        start_time = time.perf_counter()
        audit_metadata = audit_metadata or {}
        request_id = audit_metadata.get('request_id', 'unknown')
        user_email = audit_metadata.get('user_email', 'system')
        user_role = audit_metadata.get('user_role', 'system')
        endpoint = audit_metadata.get('endpoint', 'unknown')
        # 1. Pre-process Temporal & Beaconing Context
        source_ip = "0.0.0.0"
        dest_ip = None
        if request_data.network:
            source_ip = request_data.network.features.get("source_ip", "0.0.0.0")
            dest_ip = request_data.network.features.get("destination_ip") or request_data.network.features.get("dest_ip")
        elif request_data.phishing and getattr(request_data.phishing, "source_ip", None):
            source_ip = request_data.phishing.source_ip

        beaconing_analysis = {"is_beacon": False, "score": 0.0}
        if dest_ip:
            beaconing_analysis = await self.temporal_engine.analyze_beaconing(source_ip, dest_ip)

        # 1.5 Attack Chain Reconstruction (Forensics)
        # Sync SQLAlchemy work — keep it off the event loop (Postgres latency).
        attack_chain = {"status": "NO_CHAIN", "chain": []}
        if db:
            attack_chain = await asyncio.to_thread(
                self.attack_chain_engine.reconstruct, db, source_ip, user_email
            )

        # 2. Delegate to the Autonomous Multi-Agent Loop
        try:
            agent_fusion = await self.soc_agent.analyze_full_spectrum({
                "network": request_data.network.dict() if request_data.network else {},
                "phishing": request_data.phishing.dict() if request_data.phishing else {},
                "malware": {"malware_features": request_data.malware_features} if request_data.malware_features else {},
                "auth": request_data.auth,  # AuthEvent or None
                "http": request_data.http,  # HTTPEvent or None
                "temporal": {"beaconing": beaconing_analysis},
                "attack_chain": attack_chain,
                "source_ip": source_ip,
                "dest_ip": dest_ip,
                "user_id": user_email
            })
        except Exception as e:
            logger.error(f"[Fail-Suspicious] Global Pipeline Failure: {e}")
            agent_fusion = {
                "unified_risk_score": None,
                "domain_results": {
                    "network": {"threat_score": None, "status": "FAIL_SUSPICIOUS"},
                    "malware": {"threat_score": None, "status": "FAIL_SUSPICIOUS"},
                    "phishing": {"url_threat": None, "email_threat": None, "status": "FAIL_SUSPICIOUS"}
                },
                "action_plan": [{"action": "MODEL_FAILURE_FALLBACK"}],
                "status": "FAIL_SUSPICIOUS"
            }

        # Map back to existing response schema for compatibility
        threat_score = agent_fusion['unified_risk_score']
        results = agent_fusion['domain_results']
        
        scores = {
            'network_score': results['network'].get('threat_score'),
            'malware_score': results['malware'].get('threat_score'),
            'phishing_url_score': results['phishing'].get('url_threat'),
            'phishing_email_score': results['phishing'].get('email_threat'),
            'zeroday_score': agent_fusion.get('zeroday_score')
        }
        
        # 3. Temporal Context Update (State Engine)
        if not shadow_mode and threat_score is not None:
            await self.temporal_engine.add_event(source_ip, threat_score / 100.0, features=request_data.network.features if request_data.network else None)
        
        # Read-only temporal analysis is allowed in shadow mode (using PAST state)
        temporal_analysis = await self.temporal_engine.analyze_behavior(source_ip)
        temporal_analysis["beaconing"] = beaconing_analysis

        # 4. Final Meta-Decision
        fallback_active = agent_fusion.get('status') == 'FAIL_SUSPICIOUS' or any(
            s.get('status') == 'FAIL_SUSPICIOUS' for s in results.values()
        )

        confidence_data = self.confidence_agent.calculate_confidence(scores)
        agent_decision = await self.orchestration_agent.orchestrate(
            threat_score=threat_score,
            severity=("UNKNOWN" if threat_score is None else ("HIGH" if threat_score > 70 else "MEDIUM" if threat_score > 40 else "LOW")),
            confidence=(
                max(0.0, min(1.0, confidence_data['agreement'] + confidence_data['confidence_adjustment']))
                if confidence_data.get('agreement') is not None and confidence_data.get('confidence_adjustment') is not None
                else None
            ),
            temporal_risk=temporal_analysis['temporal_risk'],
            model_agreement=confidence_data['agreement'],
            explain_mode_requested=getattr(request_data, 'explain_mode', 'fast')
        )

        severity = agent_decision['final_severity']
        
        # --- REDIS FAIL-CLOSED / FAIL-SUSPICIOUS ENFORCEMENT ---
        if temporal_analysis.get("status") in ["DEGRADED", "ERROR"]:
            fallback_active = True
            logger.warning(f"[FAIL-SUSPICIOUS] Temporal Redis unavailable. Escalating {source_ip} to SUSPICIOUS.")

        if fallback_active:
            if threat_score is None:
                severity = "UNKNOWN"
            else:
                severity = "SUSPICIOUS" if severity in ("LOW", "MEDIUM", "UNKNOWN") else severity
            logger.warning("[Fail-Suspicious] Pipeline integrity compromised or state unavailable (threat_score preserved without synthetic floor).")

        action = agent_decision['response_action']
        response_action = agent_fusion['action_plan'][0] if agent_fusion['action_plan'] else {"action": "ALLOW"}

        # 6. Explainable AI (XAI)
        valid_scores = {k: v for k, v in scores.items() if v is not None}
        best_model_key = max(valid_scores, key=valid_scores.get) if valid_scores and max(valid_scores.values()) > 0 else None
        model = None
        explanation = None
        feat_names, feat_vals = [], []
        model_history = {
            domain: res.get("model_version")
            for domain, res in results.items()
            if isinstance(res, dict) and res.get("model_version")
        }
        
        if best_model_key:
            if best_model_key == 'phishing_email_score' and request_data.phishing and request_data.phishing.email_text:
                # Email explanation - use TF-IDF feature names if available
                tfidf = self.loader.get_model("phishing_email_tfidf_v2")
                model = self.loader.get_model("phishing_email_v2")
                if tfidf and hasattr(tfidf, 'get_feature_names_out'):
                    try:
                        feat_names = list(tfidf.get_feature_names_out())
                        email_features = await asyncio.to_thread(
                            tfidf.transform, [request_data.phishing.email_text.lower()]
                        )
                        feat_vals = email_features.toarray()[0].tolist()
                    except Exception:
                        feat_names = ["email_text_features"]
                        feat_vals = [1.0]
                else:
                    explanation = {"reason": "Email content analysis: suspicious patterns detected in text"}
            elif best_model_key == 'phishing_url_score' and request_data.phishing and request_data.phishing.url:
                active_url_version = results.get("phishing", {}).get("model_version")
                phish_agent = self.soc_agent.phishing_agent
                if active_url_version == "phreshphish_lex20_v1" and phish_agent._lex20_booster is not None:
                    lex_info = phish_agent._extract_lex20_features(request_data.phishing.url)
                    feat_names, feat_vals = list(lex_info.keys()), list(lex_info.values())
                    # Native LightGBM Booster exposes feature_importance() rather than feature_importances_
                    model = None
                    try:
                        imp = phish_agent._lex20_booster.feature_importance(importance_type="gain")
                        total = float(sum(imp)) or 1.0
                        ranked = sorted(zip(feat_names, imp), key=lambda x: x[1], reverse=True)[:5]
                        explanation = {
                            "type": "FAST",
                            "model_version": active_url_version,
                            "reason": f"Top lexical indicator: {ranked[0][0]}" if ranked else "Lexical URL features evaluated",
                            "top_features": [{"feature": str(k), "impact": float(v / total)} for k, v in ranked],
                        }
                    except Exception:
                        explanation = {"type": "UNAVAILABLE", "model_version": active_url_version, "reason": "Explanation unavailable for phreshphish_lex20_v1", "top_features": []}
                elif active_url_version == "core8_lgbm_v1" and phish_agent._core8_booster is not None:
                    info = self._extract_url_features_v2(request_data.phishing.url)
                    feat_names, feat_vals = list(info.keys()), list(info.values())
                    model = None
                    try:
                        imp = phish_agent._core8_booster.feature_importance(importance_type="gain")
                        total = float(sum(imp)) or 1.0
                        ranked = sorted(zip(feat_names, imp), key=lambda x: x[1], reverse=True)[:5]
                        explanation = {
                            "type": "FAST",
                            "model_version": active_url_version,
                            "reason": f"Top Core-8 indicator: {ranked[0][0]}" if ranked else "Core-8 URL features evaluated",
                            "top_features": [{"feature": str(k), "impact": float(v / total)} for k, v in ranked],
                        }
                    except Exception:
                        explanation = {"type": "UNAVAILABLE", "model_version": active_url_version, "reason": "Explanation unavailable for core8_lgbm_v1", "top_features": []}
                elif active_url_version == "legacy_v2":
                    model = self.loader.get_model("phishing_url_v2")
                    info = self._extract_url_features_v2(request_data.phishing.url)
                    feat_names, feat_vals = list(info.keys()), list(info.values())
                else:
                    model = None
                    explanation = {"type": "UNAVAILABLE", "model_version": active_url_version, "reason": "Active URL model unavailable for explanation", "top_features": []}
            elif best_model_key in ['network_score', 'zeroday_score'] and request_data.network:
                # Use the actual production primary model for explanation — the
                # previous hardcoded network_xgboost_v2 is a legacy rollback
                # artifact and produced explanations for the wrong model.
                if best_model_key == "network_score":
                    net_primary = (self.model_priorities.get('network') or {}).get('primary', 'network_isolation_forest_2026_08_12')
                    model = self.loader.get_model(net_primary)
                else:
                    model = self.loader.get_model("zeroday_autoencoder")
                if request_data.network:
                    feat_names, feat_vals = list(request_data.network.features.keys()), list(request_data.network.features.values())
            elif best_model_key == 'malware_score' and request_data.malware_features:
                model = self.loader.get_model("malware_lightgbm_2026_08")
                if request_data.malware_features:
                    feat_names, feat_vals = list(request_data.malware_features.keys()), list(request_data.malware_features.values())

        if explanation is None:
            explanation = self.explain_engine.explain(model, feat_names, feat_vals) if model and feat_names else {"reason": "Heuristic match"}
        
        # Override explanation if in fail-suspicious mode
        if agent_fusion.get("status") == "FAIL_SUSPICIOUS":
            explanation = {"reason": "MODEL_FAILURE_FALLBACK", "detail": "Intelligence pipeline encountered a runtime error."}
        
        deep_explanation = None
        if agent_decision['explain_mode'] == "FORENSIC":
            if model and feat_names:
                deep_explanation = await asyncio.to_thread(
                    self.explain_engine.deep_explain, model, feat_names, feat_vals
                )

        # 7. Final Response Construction
        confidence_value = (
            max(0.0, min(1.0, float(confidence_data['agreement'] + confidence_data['confidence_adjustment'])))
            if confidence_data.get('agreement') is not None and confidence_data.get('confidence_adjustment') is not None
            else None
        )
        result = {
            "threat_score": threat_score,
            "severity": severity,
            "action": action,
            "confidence": confidence_value,
            "temporal": {**temporal_analysis, "source_ip": source_ip},
            "explanation": explanation,
            "deep_explanation": deep_explanation,
            "response_action": response_action,
            "agent_decision": agent_decision,
            "individual_scores": scores,
            "decision_metadata": {
                "phishing_url_threshold": results.get('phishing', {}).get('url_threshold'),
                "phishing_url_model_version": results.get('phishing', {}).get('model_version'),
                "phishing_status": results.get('phishing', {}).get('status'),
            },
            "source_ip": source_ip,
            "timestamp": datetime.now().isoformat(),
            "explanation_type": agent_decision.get('explain_mode', 'FAST_XAI'),
            "model_versions_used": model_history,
            # Trusted server-side tenant resolved from verified membership (None = legacy/unscoped)
            "tenant_id": audit_metadata.get("tenant_id"),
            # Audit metadata integration
            "request_id": request_id,
            "user_email": user_email,
            "user_role": user_role,
            "endpoint": endpoint,
            # Store raw features for audit trail
            "raw_features": {
                "network_features": request_data.network.features if request_data.network else None,
                "phishing_url": request_data.phishing.url if request_data.phishing else None,
                "phishing_email_length": len(request_data.phishing.email_text) if request_data.phishing and request_data.phishing.email_text else None,
                # Full email_text intentionally NOT persisted (data minimization);
                # counterfactual simulation refuses email-only events honestly.
                "malware_features": request_data.malware_features if request_data.malware_features else None,
                "malware_features_count": len(request_data.malware_features) if request_data.malware_features else None
            },
            
            # Post-Decision Learning Metadata
            "ai_confidence": confidence_value,
            "confidence_basis": {
                "agreement_score": confidence_data["agreement"],
                "explanation_type": agent_decision.get('explain_mode'),
                "temporal_weight": 0.3 if temporal_analysis.get('is_beacon') else 0.0
            }
        }

        # 7.5 Attach Reconstruction
        result["attack_chain"] = attack_chain

        # 8. Global State Update (Shared across instances via Redis)
        if not shadow_mode:
            _tenant = result.get("tenant_id")
            system_status = await self.state_engine.update_state(threat_score / 100.0, tenant_id=_tenant) if threat_score is not None else {"state": "DEGRADED"}
            result["system_defcon"] = await self.state_engine.get_system_status(tenant_id=_tenant)
        else:
            result["system_defcon"] = {"state": "SHADOW_SIMULATION", "level": 1}

        # 9. Structured Audit Logging
        if not shadow_mode:
            Auditor.log_event("THREAT_ANALYZED", audit_metadata, db=db, extra={
                "severity": severity,
                "action": action,
                "threat_score": threat_score,
                "timestamp": result["timestamp"],
                "system_state": result["system_defcon"]["state"]
            })

            # 9. Persistence — all synchronous SQLAlchemy work is isolated in a
            # worker thread so Postgres latency cannot stall the event loop.
            # Broadcasts stay on the loop after the thread returns.
            if db:
                def _persist_block():
                    # Phase 3D.2: Generate fingerprint before saving
                    fingerprint = self.deduplication_engine._generate_fingerprint(result)
                    result["fingerprint"] = fingerprint

                    # Save threat event with fingerprint
                    saved_event = save_threat_event(db, result)
                    result["threat_event_id"] = getattr(saved_event, "id", None)

                    # Phase 3D.1: Incident Correlation (backward compatible)
                    # Check for duplicates first
                    duplicate_check = self.deduplication_engine.check_duplicate(result, db)

                    if not duplicate_check["is_duplicate"]:
                        # Process incident correlation
                        incident_info = self.incident_manager.process_event(result, db)

                        # Update ThreatEvent with incident_id and fingerprint
                        # Phase 3D.2: Now we update the saved event with incident_id and fingerprint
                        from .db.crud import update_threat_event_incident
                        update_threat_event_incident(db, result.get("request_id"), incident_info["incident_id"], fingerprint)

                        # Add incident information to response (backward compatible)
                        result["incident"] = {
                            "incident_id": incident_info["incident_id"],
                            "status": incident_info["status"],
                            "severity": incident_info["severity"],
                            "event_count": incident_info["event_count"],
                            "is_new": incident_info["is_new"],
                            "aggregate_score": incident_info["aggregate_score"],
                            "tenant_id": result.get("tenant_id"),
                        }

                        # Phase 7.3: Persist canonical evidence linked to the incident
                        # when a trusted server-side tenant_id is present.
                        trusted_tenant_id = result.get("tenant_id")
                        raw_canonical = agent_fusion.get("canonical_evidence") or []
                        persisted_records = []
                        if trusted_tenant_id and raw_canonical:
                            from .core.evidence_service import EvidenceService
                            from .security.tenant_context import TenantAwareAuditService
                            ev_svc = EvidenceService(db)
                            for ev_item in raw_canonical:
                                rec = ev_svc.persist(
                                    ev_item,
                                    tenant_id=trusted_tenant_id,
                                    incident_id=incident_info["incident_id"],
                                )
                                persisted_records.append(rec)
                                TenantAwareAuditService.record_event(
                                    "CANONICAL_EVIDENCE_PERSISTED",
                                    db=db,
                                    tenant_id=trusted_tenant_id,
                                    actor_id=audit_metadata.get("user_id") or user_email,
                                    actor_email=user_email,
                                    resource=f"evidence:{rec.id}",
                                    extra={
                                        "evidence_id": rec.id,
                                        "incident_id": incident_info["incident_id"],
                                        "source_module": rec.source_module,
                                        "analysis_status": rec.analysis_status,
                                    },
                                    commit=False,
                                )
                            result["persisted_evidence_ids"] = [r.id for r in persisted_records]
                        return {"kind": "incident", "incident_info": incident_info}
                    else:
                        # Update ThreatEvent with fingerprint even if duplicate
                        from .db.crud import update_threat_event_incident
                        update_threat_event_incident(db, result.get("request_id"), None, fingerprint)

                        result["incident"] = {
                            "incident_id": None,
                            "status": "DUPLICATE",
                            "is_duplicate": True,
                            "duplicate_count": duplicate_check["duplicate_count"],
                            "tenant_id": result.get("tenant_id"),
                        }
                        return {"kind": "duplicate"}

                try:
                    persist_info = await asyncio.to_thread(_persist_block)
                except Exception as db_err:
                    logger.error(f"Failed to persist audit event: {db_err}")
                    persist_info = None

                # Phase 3D.4: Broadcast real-time WebSocket incident updates
                if persist_info and persist_info.get("kind") == "incident":
                    try:
                        from .websocket_manager import manager
                        incident_info = persist_info["incident_info"]
                        if incident_info["is_new"]:
                            await manager.broadcast_incident_created(result["incident"])
                        else:
                            await manager.broadcast_incident_updated(incident_info["incident_id"], result["incident"])
                    except Exception as ws_err:
                        logger.debug(f"WebSocket incident broadcast skipped: {ws_err}")

        # Phase 5.2: Prometheus Metrics Observability
        try:
            from .core.metrics import (
                INFERENCE_DURATION_SECONDS,
                INFERENCE_TOTAL,
                INFERENCE_ERRORS_TOTAL,
                DETECTION_EVENTS_TOTAL,
                DETECTION_ALERTS_TOTAL,
                DETECTION_ERRORS_TOTAL,
            )
            vector = "network"
            if request_data.http:
                vector = "http"
            elif request_data.auth:
                vector = "auth"
            elif request_data.malware_features:
                vector = "malware"
            elif request_data.phishing:
                vector = "phishing_url" if getattr(request_data.phishing, "url", None) else "phishing_email"

            duration = time.perf_counter() - start_time
            INFERENCE_DURATION_SECONDS.labels(model_vector=vector).observe(duration)
            INFERENCE_TOTAL.labels(model_vector=vector).inc()

            if fallback_active:
                INFERENCE_ERRORS_TOTAL.labels(model_vector=vector).inc()
                DETECTION_ERRORS_TOTAL.labels(vector=vector).inc()

            norm_severity = severity.upper() if severity in ["LOW", "MEDIUM", "HIGH", "CRITICAL"] else "HIGH"
            DETECTION_EVENTS_TOTAL.labels(vector=vector, severity=norm_severity).inc()

            if threat_score is not None and threat_score >= 50:
                DETECTION_ALERTS_TOTAL.labels(vector=vector).inc()
        except Exception as metric_err:
            logger.debug(f"[Metrics] Inference metrics record error: {metric_err}")

        return result
