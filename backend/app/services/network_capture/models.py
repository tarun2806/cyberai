"""Data models for metadata-only network packet capture and flow anomaly detection."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class CaptureState(str, Enum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    STOPPING = "STOPPING"
    ERROR = "ERROR"
    PERMISSION_DENIED = "PERMISSION_DENIED"


@dataclass(frozen=True)
class InterfaceInfo:
    name: str
    kind: str  # loopback | wifi | ethernet | virtual | unknown
    is_up: bool
    addresses: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PacketMetadata:
    """Strictly metadata-only packet summary. Never contains payloads, cookies, or credentials."""

    event_id: str
    timestamp: float
    interface: str
    src_ip: str
    dst_ip: str
    src_port: Optional[int]
    dst_port: Optional[int]
    protocol: str  # TCP | UDP | ICMP | ICMPv6 | OTHER
    length: int
    tcp_flags: str  # e.g. "S", "SA", "A", "FA", "R", ""
    direction: str  # forward | backward | unknown
    flow_id: str
    ip_version: int  # 4 | 6


@dataclass(frozen=True)
class FlowSummary:
    flow_id: str
    src_ip: str
    dst_ip: str
    src_port: Optional[int]
    dst_port: Optional[int]
    protocol: str
    start_time: float
    last_seen: float
    duration_s: float
    fwd_packets: int
    bwd_packets: int
    fwd_bytes: int
    bwd_bytes: int
    pkt_len_min: int
    pkt_len_max: int
    pkt_len_mean: float
    iat_mean_ms: float
    syn_count: int
    ack_count: int
    fin_count: int
    rst_count: int
    detection_status: str  # normal | anomaly | insufficient_telemetry
    detection_source: str  # behavioral | ml | both | none
    explanation: Optional[str] = None


@dataclass(frozen=True)
class BehavioralAnomaly:
    event_id: str
    timestamp: float
    tenant_id: str
    rule: str
    severity: str  # LOW | MEDIUM | HIGH | CRITICAL
    src_ip: str
    dst_ip: Optional[str]
    flow_id: Optional[str]
    protocol: str
    threat_score: float  # [0.0, 1.0]
    detection_source: str  # "behavioral"
    explanation: str
    evidence: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class CaptureStats:
    captured_packets: int
    observed_flows: int
    normal_flows: int
    anomalies_detected: int
    capture_drops: int
    bytes_observed: int
    packets_per_second: float
    active_duration_s: float
    interface: Optional[str]
    state: CaptureState
