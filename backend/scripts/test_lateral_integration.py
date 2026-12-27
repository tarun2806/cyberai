import sys
import os
import asyncio
from typing import Dict, Any

# Add the backend directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.agents.correlation_agent import CorrelationAgent
from app.core.redis_client import RedisClient

async def test_lateral_movement_detection():
    print("[*] Initializing Lateral Movement Integration Test...")
    
    # Ensure Redis is connected
    redis_mgr = RedisClient.get_instance()
    await redis_mgr.connect()
    
    if not redis_mgr.is_alive():
        print("[!] Redis not available. Skipping test.")
        return

    correlator = CorrelationAgent()
    
    source_ip = "10.0.0.5"
    user_id = "admin@cyberai.com"
    
    print(f"[*] Simulating Lateral Movement from {source_ip} (User: {user_id})")
    
    # Simulate 6 connections to DIFFERENT hosts to trigger fan-out
    for i in range(1, 8):
        dest_ip = f"10.0.0.{100 + i}"
        print(f"    [-] Connection {i}: {source_ip} -> {dest_ip}")
        
        # Initial scores (low risk)
        scores = {"network_score": 0.1, "malware_score": 0.1}
        
        context = {
            "source_ip": source_ip,
            "dest_ip": dest_ip,
            "user_id": user_id
        }
        
        notes = await correlator.correlate(scores, extra_context=context)
        
        print(f"        -> Notes: {notes}")
        print(f"        -> Network Score: {scores['network_score']}")
        
        if scores['network_score'] > 0.9:
            print(f"    [✔] CRITICAL ESCALATION DETECTED at connection {i}!")
            break

    # Cleanup
    print("\n[*] Resetting test node state...")
    await correlator.lateral_graph.reset_node(source_ip)
    await redis_mgr.disconnect()

if __name__ == "__main__":
    asyncio.run(test_lateral_movement_detection())
