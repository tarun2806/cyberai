from fastapi import APIRouter, WebSocket
import asyncio
import random

router = APIRouter()

@router.get("/status")
def network_status():
    return {"status": "Monitoring", "active_connections": 12}

@router.websocket("/ws/monitor")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    import psutil
    import time
    
    try:
        while True:
            # Get real network connections
            connections = psutil.net_connections(kind='inet')
            # Filter for ESTABLISHED
            active = [c for c in connections if c.status == 'ESTABLISHED']
            
            if active:
                conn = random.choice(active) # Pick one to stream
                laddr = f"{conn.laddr.ip}:{conn.laddr.port}"
                raddr = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "Unknown"
                
                # Simple anomaly detection: non-standard ports or external IPs could be flagged
                is_anomaly = conn.raddr.port not in [80, 443, 53, 8080] if conn.raddr else False
                
                data = {
                    "source_ip": laddr,
                    "destination_ip": raddr,
                    "protocol": "TCP" if conn.type == 1 else "UDP",
                    "size": random.randint(100, 2000), # Size isn't easily available in net_connections, simulating
                    "anomaly": is_anomaly
                }
                
                if is_anomaly:
                     # Log to state if anomalous
                     pass 
                     
                await websocket.send_json(data)
            else:
                 # Fallback if no active connections
                data = {
                    "source_ip": "127.0.0.1",
                    "destination_ip": "0.0.0.0",
                    "protocol": "IDLE",
                    "size": 0,
                    "anomaly": False
                }
                await websocket.send_json(data)
                
            await asyncio.sleep(0.5) # Send data every 0.5s
    except Exception as e:
        print(f"Connection closed: {e}")
