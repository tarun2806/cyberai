from datetime import datetime

class SystemState:
    def __init__(self):
        self.active_threats = []
        self.logs = []
        self.quarantined_ips = []
        
    def add_log(self, source, message, severity="Info"):
        log = {
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "message": message,
            "severity": severity
        }
        self.logs.append(log)
        # Keep only last 100 logs
        if len(self.logs) > 100:
            self.logs.pop(0)
            
    def add_threat(self, threat_type, details, severity="High"):
        threat = {
            "id": len(self.active_threats) + 1,
            "type": threat_type,
            "details": details,
            "severity": severity,
            "status": "Active",
            "timestamp": datetime.now().isoformat()
        }
        self.active_threats.append(threat)
        self.add_log(threat_type, f"New threat detected: {details}", severity)
        
    def quarantine_ip(self, ip):
        if ip not in self.quarantined_ips:
            self.quarantined_ips.append(ip)
            self.add_log("System", f"IP {ip} has been quarantined.", "High")
            
    def get_summary(self):
        return {
            "threats_count": len(self.active_threats),
            "quarantined_count": len(self.quarantined_ips),
            "recent_logs": self.logs[-5:]
        }

# Global State Instance
state = SystemState()
