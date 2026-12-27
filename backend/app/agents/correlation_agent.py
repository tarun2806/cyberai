from ..core.lateral_graph import LateralGraph
import logging

logger = logging.getLogger("CorrelationAgent")

class CorrelationAgent:
    """
    CorrelationAgent: Checks for agreement or conflicts between detection signals.
    Helps identify if multiple subsystems are confirming a threat or if signals are isolated.
    Enriched with Lateral Movement detection using host interaction graphs.
    """
    def __init__(self):
        self.name = "CorrelationAgent"
        self.lateral_graph = LateralGraph()

    async def correlate(self, scores, extra_context=None):
        """
        Analyzes the cross-detector signals and model fusion disagreements.
        Enriched with C2 beaconing and Lateral Movement analysis.
        """
        correlation_notes = []
        extra_context = extra_context or {}
        
        # 1. Model Disagreement Signals (V2 Enrichment)
        fusion_context = extra_context.get('fusion', {})
        for domain, meta in fusion_context.items():
            disagreement = meta.get('disagreement', 0)
            if disagreement > 0.4:
                correlation_notes.append(f"Model Conflict [{domain.upper()}]: Primary and Secondary models show significant disagreement ({disagreement:.2f}). Escalating for manual review.")
        
        # 2. C2 Beaconing Correlation (Egress Analysis)
        temporal_context = extra_context.get('temporal', {})
        beacon_data = temporal_context.get('beaconing', {})
        if beacon_data.get('is_beacon'):
            score = beacon_data.get('score', 0)
            interval = beacon_data.get('interval', 0)
            correlation_notes.append(f"C2 BEACON DETECTED: Highly periodic traffic identified (Interval: {interval:.1f}s, Confidence: {score:.2f}).")
            
            # Correlation with Malware
            if scores.get('malware_score', 0) > 0.4:
                correlation_notes.append("CRITICAL: Periodicity (Beaconing) correlated with suspicious file behavior. High probability of active C2 infection.")

        # 3. Lateral Movement Analysis (Graph-based interaction tracking)
        # Using Redis-backed heuristic engine to identify post-compromise exploration.
        source_ip = extra_context.get('source_ip', 'unknown')
        dest_ip = extra_context.get('dest_ip')
        user_id = extra_context.get('user_id')
        
        if source_ip and dest_ip:
            lateral_results = await self.lateral_graph.record_activity(
                source_ip=source_ip, 
                dest_ip=dest_ip, 
                user_id=user_id
            )
            
            if lateral_results["risk"] != "LOW":
                for note in lateral_results["notes"]:
                    correlation_notes.append(note)
                
                # Direct Risk Escalation: If lateral movement is confirmed high-risk,
                # we boost the network score to force a CRITICAL alert.
                if lateral_results["risk"] in ["HIGH", "CRITICAL"]:
                    correlation_notes.append(f"FORCE_CRITICAL: Lateral Movement Pattern detected from source {source_ip}.")
                    scores['network_score'] = max(scores.get('network_score', 0), 0.95)

        # 4. Multi-vector attacks (Network + Phishing or Malware)
        if scores.get('network_score', 0) > 0.5 and (scores.get('malware_score', 0) > 0.5 or scores.get('phishing_url_score', 0) > 0.5):
            correlation_notes.append("Multi-vector alignment detected: Network + Payload/URL indicators.")
        
        # 5. Attack Chain Narrative Enrichment
        chain_data = extra_context.get('attack_chain', {})
        if chain_data.get('status') != "NO_CHAIN":
            correlation_notes.append(f"FORENSIC CHAIN DETECTED: {chain_data.get('narrative').split(' reconstructed:')[0]}")
            if chain_data.get('confidence', 0) > 0.7:
                correlation_notes.append("High-confidence multi-stage attack pattern confirmed from historical telemetry.")

        # Checking for \"Silent\" Beacons (Low overall score but high periodicity)
        if beacon_data.get('is_beacon') and scores.get('network_score', 0) < 0.2:
            correlation_notes.append("Stealth Signal: Low-volume traffic exhibits high periodicity. Potential covert channel / beaconing.")

        # Check for potential Zero-Day agreement
        if scores.get('zeroday_score', 0) > 0.7:
            if scores.get('network_score', 0) > 0.4:
                correlation_notes.append("High confidence Zero-Day: Anomaly detector confirmed by Baseline Network model.")
            else:
                correlation_notes.append("Isolated Zero-Day anomaly: High reconstruction error without baseline network signature (Potential Unknown Threat).")

        # Conflict Detection: High malware but zero network activity (Suspiciously quiet)
        if scores.get('malware_score', 0) > 0.8 and scores.get('network_score', 0) < 0.1:
             correlation_notes.append("Passive Malware detected: High malware score with negligible network activity.")

        if not correlation_notes:
            correlation_notes.append("No significant cross-vector correlations found.")

        return correlation_notes
