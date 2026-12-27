import sys
import os
import asyncio
from typing import Dict, Any

# Add the backend directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal, engine
from app.db.crud import create_audit_log
from app.db.models import AuditLog, Base
from app.core.audit_logger import Auditor
from app.core.state_engine import StateEngine

# Ensure tables exist (specifically for the new hash columns)
Base.metadata.create_all(bind=engine)

async def validate_forensic_integrity():
    db = SessionLocal()
    print("[*] Initializing Forensic Validation...")
    
    # 1. Create a clean chain
    print("[*] Creating legitimate audit chain...")
    for i in range(3):
        create_audit_log(db, {
            "user_id": f"user_{i}",
            "user_email": f"user_{i}@cyberai.com",
            "action": "LOGIN_SUCCESS",
            "resource": "/api/login",
            "ip_address": "127.0.0.1",
            "success": True,
            "metadata": {"test": i}
        })
    
    report = Auditor.verify_integrity(db)
    print(f"    [-] Initial Chain Status: {report['status']} (Records: {report['total_records']})")
    
    if report["status"] != "SECURE":
        print("    [!] Error: Initial chain is not secure.")
        return

    # 2. Simulate Tampering (Update an old record)
    print("\n[*] Simulating Unauthorized Database Modification (TAMPERING)...")
    last_logs = db.query(AuditLog).all()
    target_log = last_logs[1] # Target the middle one
    print(f"    [-] Modifying Record ID {target_log.id}: Changing 'success' from True to False")
    
    # We bypass the API and modify the DB directly
    target_log.success = False
    db.commit()

    # 3. Verify Tamper Detection
    print("\n[*] Running Integrity Check...")
    tamper_report = Auditor.verify_integrity(db)
    print(f"    [!] Chain Status: {tamper_report['status']}")
    print(f"    [!] Issues Detected: {tamper_report['tampered_count']}")
    
    for issue in tamper_report["issues"]:
        print(f"        -> Record {issue['id']} {issue['error']}")

    if tamper_report["status"] == "TAMPERED":
        print("    [✔] TAMPER-EVIDENCE VERIFIED.")
    else:
        print("    [✘] FAILED TO DETECT TAMPERING.")
        return

    # 4. Verify DEFCON Escalation
    print("\n[*] Testing Automated Infrastructure Escalation...")
    engine = StateEngine()
    initial_status = await engine.get_system_status()
    print(f"    [-] Initial DEFCON: {initial_status['state']}")
    
    print("    [-] Triggering verify_and_escalate()...")
    await Auditor.verify_and_escalate(db)
    
    escalated_status = await engine.get_system_status()
    print(f"    [!] Escalated DEFCON: {escalated_status['state']}")
    
    if escalated_status['state'] == 'CRITICAL':
        print("    [✔] DEFCON ESCALATION VERIFIED.")
    else:
        print("    [✘] DEFCON ESCALATION FAILED.")

    # Cleanup
    print("\n[*] Cleaning up test records...")
    db.query(AuditLog).delete()
    db.commit()
    db.close()

if __name__ == "__main__":
    asyncio.run(validate_forensic_integrity())
