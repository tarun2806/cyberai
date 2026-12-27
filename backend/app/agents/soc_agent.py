import logging
from .phishing_agent import PhishingAgent
from .malware_agent import MalwareAgent
from .network_agent import NetworkAgent
from .auth_agent import AuthAgent
from ..core.risk_engine import RiskEngine
from .correlation_agent import CorrelationAgent
from ..core.http_detection import HTTPDetector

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
            results['auth'] = {"threat_score": 0.0, "status": "CLEAN"}
            
        # HTTP (SQLi, XSS)
        http_data = event_telemetry.get('http')
        if http_data:
            # Pydantic model might be passed as dict or object
            h_obs = http_data.model_dump() if hasattr(http_data, "model_dump") else http_data
            results['http'] = self.http_detector.analyze(h_obs)
        else:
            results['http'] = {"threat_score": 0.0, "status": "CLEAN"}

        # 2. Score Aggregation
        scores_for_fusion = {
            'network_score': results['network'].get('threat_score', 0),
            'malware_score': results['malware'].get('threat_score', 0),
            'phishing_url_score': results['phishing'].get('url_threat', 0),
            'phishing_email_score': results['phishing'].get('email_threat', 0),
            'zeroday_score': results['network'].get('zeroday_score', 0),
            'auth_score': results['auth'].get('threat_score', 0),
            'http_score': results['http'].get('threat_score', 0)
        }
        
        # 3. Strategic Correlation (Enriched with Lateral & Beacon context)
        correlation_alignment = await self.correlator.correlate(scores_for_fusion, extra_context=event_telemetry)
        
        # 4. Final Risk Fusion
        # Boost if beaconing is detected
        beacon_data = event_telemetry.get('temporal', {}).get('beaconing', {})
        if beacon_data.get('is_beacon'):
            beacon_score = beacon_data.get('score', 0)
            scores_for_fusion['network_score'] = max(scores_for_fusion['network_score'], beacon_score)

        risk_result = self.risk_engine.calculate_risk(scores_for_fusion)
        final_risk = int(risk_result['aggregate_score'] * 100)
        
        # 4. Global Action Authorization
        action_plan = self._authorize_actions(results, final_risk / 100.0)
        
        status = "FAIL_SUSPICIOUS" if any(r.get('status') == "FAIL_SUSPICIOUS" for r in results.values()) else "SECURE"
        
        return {
            "unified_risk_score": final_risk,
            "domain_results": results,
            "correlations": correlation_alignment,
            "action_plan": action_plan,
            "summary": "Multi-agent threat fusion complete." if status != "FAIL_SUSPICIOUS" else "Multi-agent threat fusion with safety fallbacks active.",
            "status": status
        }

    def _authorize_actions(self, results, final_risk):
        # 5. Policy Enforcement (Human-in-the-Loop)
        from ..core.policy_engine import PolicyEngine
        
        plan = []
        # Check Network
        if results['network']['threat_score'] > 0.85:
            raw_action = self.network_agent.act(results['network'])
            final_action, reason, policy = PolicyEngine.evaluate_action(
                raw_action["action"], 
                int(results['network']['threat_score'] * 100), 
                "CRITICAL" if results['network']['threat_score'] > 0.9 else "HIGH"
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
        if results['malware']['threat_score'] > 0.85:
            raw_action = self.malware_agent.act(results['malware'])
            final_action, reason, policy = PolicyEngine.evaluate_action(
                raw_action["action"],
                int(results['malware']['threat_score'] * 100),
                "CRITICAL" if results['malware']['threat_score'] > 0.9 else "HIGH"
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
