#!/usr/bin/env python3
import sqlite3
import json
import hashlib
import sys
import os

def verify_audit_trail(db_path):
    """
    Offline verification of the CyberAI hash-chained audit trail.
    No reliance on the application server or ORM.
    """
    if not os.path.exists(db_path):
        print(f"[-] Error: Database not found at {db_path}")
        return False

    print(f"[*] Starting offline forensic audit of: {db_path}")
    
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT * FROM audit_logs ORDER BY id ASC")
        logs = cursor.fetchall()
    except sqlite3.OperationalError as e:
        print(f"[-] Database error: {e}")
        return False

    if not logs:
        print("[!] Audit trail is empty.")
        return True

    expected_previous_hash = "GENESIS"
    tampered_records = []
    
    for row in logs:
        log_id = row['id']
        previous_hash = row['previous_hash']
        entry_hash = row['entry_hash']
        
        # 1. Chain Link Verification
        if previous_hash != expected_previous_hash:
            tampered_records.append({
                "id": log_id,
                "type": "CHAIN_BREAK",
                "details": f"Expected previous hash {expected_previous_hash}, but found {previous_hash}"
            })

        # 2. Content Integrity Verification
        content_to_hash = {
            "user_id": row['user_id'],
            "user_email": row['user_email'],
            "action": row['action'],
            "resource": row['resource'],
            "ip_address": row['ip_address'],
            "success": bool(row['success']) if row['success'] is not None else None,
            "timestamp": row['timestamp'], # SQLite stores as string usually
            "metadata": json.loads(row['metadata']) if row['metadata'] else {}
        }
        
        json_data = json.dumps(content_to_hash, sort_keys=True)
        hash_input = f"{previous_hash}|{json_data}"
        recalculated_hash = hashlib.sha256(hash_input.encode()).hexdigest()

        if entry_hash != recalculated_hash:
            tampered_records.append({
                "id": log_id,
                "type": "CONTENT_MUTATION",
                "details": f"Record {log_id} has been modified. Hash mismatch."
            })

        expected_previous_hash = entry_hash

    if not tampered_records:
        print(f"[+] SUCCESS: Forensic chain is intact. Verified {len(logs)} records.")
        return True
    else:
        print(f"[-] CRITICAL: Audit trail TAMPERING detected!")
        print(f"[-] Found {len(tampered_records)} anomalies.")
        for issue in tampered_records:
            print(f"    - [Record {issue['id']}] {issue['type']}: {issue['details']}")
        return False

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/cyberai.db"
    if not verify_audit_trail(path):
        sys.exit(1)
