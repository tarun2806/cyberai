import logging
from .phishing_agent import PhishingAgent
from .malware_agent import MalwareAgent
from .network_agent import NetworkAgent
from .auth_agent import AuthAgent
from ..core.risk_engine import RiskEngine
from .correlation_agent import CorrelationAgent
from ..core.http_detection import HTTPDetector
from ..core.canonical_evidence import (
    adapt_auth_evidence,
    adapt_http_evidence,
    adapt_malware_evidence,
    adapt_network_evidence,
    adapt_phishing_evidence,
)

class SOCAgent:
    """
    SOCAgent: The master orchestrator (The Conductor).
    Fuses signals from domain-specific agents into high-level intelligence.
    NOTE: This agent does NOT learn online.
    """
    def __init__(self, temporal_engine=None):
        self.logger = logging.getLogger("SOCAgent")
        self.phishing_agent = PhishingAgent()
        self.malware_agent = MalwareAgent()
        self.network_agent = NetworkAgent(temporal_engine=temporal_engine)
        self.auth_agent = AuthAgent()
        self.http_detector = HTTPDetector()
        
        self.risk_engine = RiskEngine()
        self.correlator = CorrelationAgent()

    async def analyze_full_spectrum(self, event_telemetry: dict):
        """
        Coordinates the multi-agent detection loop.
        """
        # 1. Parallel Observation & Decision (Domain Autonomy)
        # In a production Kafka system, these would trigger via event buses.
        
        results = {}
        
        # Phishing
        p_obs = self.phishing_agent.observe(event_telemetry.get('phishing', {}))
        results['phishing'] = await self.phishing_agent.decide(p_obs)
        
        # Malware
        m_obs = self.malware_agent.observe(event_telemetry.get('malware', {}))
        results['malware'] = await self.malware_agent.decide(m_obs)
        
        # Network
        n_obs = self.network_agent.observe(event_telemetry.get('network', {}))
        results['network'] = await self.network_agent.decide(n_obs)
        
        # Authentication
        auth_data = event_telemetry.get('auth')
        if auth_data:
            # Pydantic model might be passed as dict or object
            a_obs = self.auth_agent.observe(auth_data.model_dump() if hasattr(auth_data, "model_dump") else auth_data)
            results['auth'] = await self.auth_agent.decide(a_obs)
        else:
            results['auth'] = {"threat_score": None, "status": "INSUFFICIENT_EVIDENCE"}
            
        # HTTP (SQLi, XSS)
        http_data = event_telemetry.get('http')
        if http_data:
            # Pydantic model might be passed as dict or object
            h_obs = http_data.model_dump() if hasattr(http_data, "model_dump") else http_data
            results['http'] = self.http_detector.analyze(h_obs)
        else:
            results['http'] = {"threat_score": None, "status": "INSUFFICIENT_EVIDENCE"}

        # 2. Score Aggregation (availability-aware — never coerce invalid_input None to 0.0)
        network_result = results.get('network', {})
        network_invalid = (
            isinstance(network_result, dict)
            and network_result.get('status') == "invalid_input"
        )
        if network_invalid:
            network_result["analysis_available"] = False
            network_result["risk_contribution"] = None
            net_score_input = None
            zd_score_input = None
        else:
            net_score_input = network_result.get('threat_score')
            zd_score_input = network_result.get('zeroday_score')

        # Canonical phishing aggregate (never average or double-count sub-scores)
        phishing_result = results.get('phishing', {}) if isinstance(results.get('phishing'), dict) else {}
        def _valid_unit_score(v):
            import math
            return (
                v is not None
                and not isinstance(v, bool)
                and isinstance(v, (int, float))
                and math.isfinite(float(v))
                and 0.0 <= float(v) <= 1.0
            )
        explicit_phish = phishing_result.get('phishing_score')
        ph_url = phishing_result.get('url_threat')
        ph_email = phishing_result.get('email_threat')
        if _valid_unit_score(explicit_phish):
            canonical_phishing_score = float(explicit_phish)
        else:
            valid_components = [float(x) for x in (ph_url, ph_email) if _valid_unit_score(x)]
            canonical_phishing_score = max(valid_components) if valid_components else None

        scores_for_fusion = {
            'network_score': net_score_input,
            'malware_score': results['malware'].get('threat_score'),
            'phishing_score': canonical_phishing_score,
            'phishing_url_score': float(ph_url) if _valid_unit_score(ph_url) else None,
            'phishing_email_score': float(ph_email) if _valid_unit_score(ph_email) else None,
            'zeroday_score': zd_score_input,
            'auth_score': results['auth'].get('threat_score'),
            'http_score': results['http'].get('threat_score')
        }
        
        # 3. Strategic Correlation (Enriched with Lateral & Beacon context)
        correlation_alignment = await self.correlator.correlate(scores_for_fusion, extra_context=event_telemetry)
        
        # 4. Final Risk Fusion
        # Boost if beaconing is detected (only when network evidence is available)
        beacon_data = event_telemetry.get('temporal', {}).get('beaconing', {})
        if beacon_data.get('is_beacon') and scores_for_fusion['network_score'] is not None:
            beacon_score = beacon_data.get('score', 0)
            scores_for_fusion['network_score'] = max(scores_for_fusion['network_score'], beacon_score)

        risk_result = self.risk_engine.calculate_risk(scores_for_fusion)
        agg = risk_result.get('aggregate_score')
        final_risk = int(agg * 100) if agg is not None else None
        
        # 4. Global Action Authorization
        action_plan = self._authorize_actions(results, (final_risk / 100.0) if final_risk is not None else None)
        
        if agg is None:
            status = "INSUFFICIENT_EVIDENCE"
        elif network_invalid:
            status = "PARTIAL_ANALYSIS"
        elif any(r.get('status') == "FAIL_SUSPICIOUS" for r in results.values()):
            status = "FAIL_SUSPICIOUS"
        else:
            status = "SECURE"
        
        canonical_evidence = [
            adapt_network_evidence(results['network']).model_dump(mode="json"),
            adapt_malware_evidence(results['malware']).model_dump(mode="json"),
            adapt_phishing_evidence(results['phishing']).model_dump(mode="json"),
            adapt_auth_evidence(results['auth']).model_dump(mode="json"),
            adapt_http_evidence(results['http']).model_dump(mode="json"),
        ]

        return {
            "unified_risk_score": final_risk,
            "severity": risk_result.get("severity"),
            "available_signals": risk_result.get("available_signals", []),
            "unavailable_signals": risk_result.get("unavailable_signals", []),
            "network_analysis_available": not network_invalid,
            "canonical_evidence": canonical_evidence,
            "domain_results": results,
            "correlations": correlation_alignment,
            "action_plan": action_plan,
            "summary": (
                "Insufficient evidence: all detection signals unavailable."
                if status == "INSUFFICIENT_EVIDENCE"
                else "Partial multi-agent fusion: network analysis unavailable (invalid_input)."
                if status == "PARTIAL_ANALYSIS"
                else "Multi-agent threat fusion with safety fallbacks active."
                if status == "FAIL_SUSPICIOUS"
                else "Multi-agent threat fusion complete."
            ),
            "status": status
        }

    def _authorize_actions(self, results, final_risk):
        # 5. Policy Enforcement (Human-in-the-Loop)
        from ..core.policy_engine import PolicyEngine
        
        plan = []
        # Check Network (strictly block invalid_input / None threat_score)
        net_res = results.get('network', {})
        net_threat = net_res.get('threat_score')
        if (
            net_res.get('status') != "invalid_input"
            and isinstance(net_threat, (int, float))
            and not isinstance(net_threat, bool)
            and net_threat > 0.85
        ):
            raw_action = self.network_agent.act(net_res)
            final_action, reason, policy = PolicyEngine.evaluate_action(
                raw_action["action"],
                int(net_threat * 100),
                "CRITICAL" if net_threat > 0.9 else "HIGH"
            )
            plan.append({
                "target": "network",
                "proposed_action": raw_action["action"],
                "final_action": final_action,
                "reason": reason,
                "meta": raw_action,
                "policy_snapshot": policy
            })

        # Check Malware
        mal_res = results.get('malware', {})
        mal_threat = mal_res.get('threat_score')
        if (
            mal_res.get('status') != "invalid_input"
            and isinstance(mal_threat, (int, float))
            and not isinstance(mal_threat, bool)
            and mal_threat > 0.85
        ):
            raw_action = self.malware_agent.act(mal_res)
            final_action, reason, policy = PolicyEngine.evaluate_action(
                raw_action["action"],
                int(mal_threat * 100),
                "CRITICAL" if mal_threat > 0.9 else "HIGH"
            )
            plan.append({
                "target": "malware",
                "proposed_action": raw_action["action"], 
                "final_action": final_action,
                "reason": reason,
                "meta": raw_action,
                "policy_snapshot": policy
            })
            
        return plan
