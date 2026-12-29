"""Bounded bidirectional flow aggregation, explainable behavioral detectors, and strict ML adapter."""
from __future__ import annotations

import hashlib
import time
import uuid
from collections import OrderedDict, deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional, Set, Tuple

from .models import BehavioralAnomaly, FlowSummary, PacketMetadata


def canonical_flow_key(
    src_ip: str,
    dst_ip: str,
    src_port: Optional[int],
    dst_port: Optional[int],
    protocol: str,
) -> Tuple[str, str]:
    """Return (flow_id, direction) using lexicographically ordered endpoint tuples."""
    a = (src_ip, src_port or 0)
    b = (dst_ip, dst_port or 0)
    if a <= b:
        raw = f"{protocol}|{a[0]}:{a[1]}|{b[0]}:{b[1]}"
        direction = "forward"
    else:
        raw = f"{protocol}|{b[0]}:{b[1]}|{a[0]}:{a[1]}"
        direction = "backward"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16], direction


@dataclass
class _FlowState:
    flow_id: str
    src_ip: str
    dst_ip: str
    src_port: Optional[int]
    dst_port: Optional[int]
    protocol: str
    start_time: float
    last_seen: float
    fwd_packets: int = 0
    bwd_packets: int = 0
    fwd_bytes: int = 0
    bwd_bytes: int = 0
    pkt_len_min: int = 0
    pkt_len_max: int = 0
    pkt_len_sum: int = 0
    iat_sum_ms: float = 0.0
    iat_count: int = 0
    syn_count: int = 0
    ack_count: int = 0
    fin_count: int = 0
    rst_count: int = 0
    flagged_rule: Optional[str] = None
    flagged_reason: Optional[str] = None

    def to_summary(self) -> FlowSummary:
        total_pkts = max(1, self.fwd_packets + self.bwd_packets)
        return FlowSummary(
            flow_id=self.flow_id,
            src_ip=self.src_ip,
            dst_ip=self.dst_ip,
            src_port=self.src_port,
            dst_port=self.dst_port,
            protocol=self.protocol,
            start_time=self.start_time,
            last_seen=self.last_seen,
            duration_s=round(max(0.0, self.last_seen - self.start_time), 4),
            fwd_packets=self.fwd_packets,
            bwd_packets=self.bwd_packets,
            fwd_bytes=self.fwd_bytes,
            bwd_bytes=self.bwd_bytes,
            pkt_len_min=self.pkt_len_min,
            pkt_len_max=self.pkt_len_max,
            pkt_len_mean=round(self.pkt_len_sum / total_pkts, 2),
            iat_mean_ms=round(self.iat_sum_ms / self.iat_count, 3) if self.iat_count else 0.0,
            syn_count=self.syn_count,
            ack_count=self.ack_count,
            fin_count=self.fin_count,
            rst_count=self.rst_count,
            detection_status="anomaly" if self.flagged_rule else "normal",
            detection_source="behavioral" if self.flagged_rule else "none",
            explanation=self.flagged_reason,
        )


@dataclass
class _SourceWindow:
    timestamps: Deque[float] = field(default_factory=lambda: deque(maxlen=500))
    byte_events: Deque[Tuple[float, int]] = field(default_factory=lambda: deque(maxlen=500))
    dst_ports: Set[int] = field(default_factory=set)
    dst_hosts: Set[str] = field(default_factory=set)
    syn_count: int = 0
    last_alert_by_rule: Dict[str, float] = field(default_factory=dict)


class FlowAggregator:
    """Bounded bidirectional flow table with explainable behavioral detectors."""

    def __init__(
        self,
        *,
        max_flows: int = 4096,
        idle_timeout_s: float = 60.0,
        window_s: float = 10.0,
        syn_scan_threshold: int = 12,
        port_scan_threshold: int = 15,
        conn_rate_threshold: int = 60,
        host_diversity_threshold: int = 12,
        burst_bytes_threshold: int = 2_000_000,
        alert_cooldown_s: float = 15.0,
        max_sources: int = 1024,
    ) -> None:
        self.max_flows = max(16, max_flows)
        self.idle_timeout_s = max(1.0, idle_timeout_s)
        self.window_s = max(1.0, window_s)
        self.syn_scan_threshold = syn_scan_threshold
        self.port_scan_threshold = port_scan_threshold
        self.conn_rate_threshold = conn_rate_threshold
        self.host_diversity_threshold = host_diversity_threshold
        self.burst_bytes_threshold = burst_bytes_threshold
        self.alert_cooldown_s = alert_cooldown_s
        self.max_sources = max(16, max_sources)

        self._flows: "OrderedDict[str, _FlowState]" = OrderedDict()
        self._sources: "OrderedDict[str, _SourceWindow]" = OrderedDict()
        self.total_flows_created = 0
        self.total_flows_expired = 0

    def ingest(self, pkt: PacketMetadata, *, tenant_id: str) -> List[BehavioralAnomaly]:
        """Update bounded flow table & evaluate behavioral detectors on packet metadata."""
        now = pkt.timestamp
        self.expire_idle(now)

        flow = self._flows.get(pkt.flow_id)
        if flow is None:
            while len(self._flows) >= self.max_flows:
                self._flows.popitem(last=False)
                self.total_flows_expired += 1
            flow = _FlowState(
                flow_id=pkt.flow_id,
                src_ip=pkt.src_ip,
                dst_ip=pkt.dst_ip,
                src_port=pkt.src_port,
                dst_port=pkt.dst_port,
                protocol=pkt.protocol,
                start_time=now,
                last_seen=now,
                pkt_len_min=pkt.length,
                pkt_len_max=pkt.length,
            )
            self._flows[pkt.flow_id] = flow
            self.total_flows_created += 1
        else:
            iat_ms = max(0.0, (now - flow.last_seen) * 1000.0)
            flow.iat_sum_ms += iat_ms
            flow.iat_count += 1
            flow.last_seen = now
            flow.pkt_len_min = min(flow.pkt_len_min, pkt.length)
            flow.pkt_len_max = max(flow.pkt_len_max, pkt.length)
            self._flows.move_to_end(pkt.flow_id)

        flow.pkt_len_sum += pkt.length
        if pkt.direction == "forward":
            flow.fwd_packets += 1
            flow.fwd_bytes += pkt.length
        else:
            flow.bwd_packets += 1
            flow.bwd_bytes += pkt.length

        flags = pkt.tcp_flags or ""
        if "S" in flags and "A" not in flags:
            flow.syn_count += 1
        if "A" in flags:
            flow.ack_count += 1
        if "F" in flags:
            flow.fin_count += 1
        if "R" in flags:
            flow.rst_count += 1

        return self._evaluate_behavioral(pkt, flow, tenant_id=tenant_id)

    def _evaluate_behavioral(
        self, pkt: PacketMetadata, flow: _FlowState, *, tenant_id: str
    ) -> List[BehavioralAnomaly]:
        sw = self._sources.get(pkt.src_ip)
        if sw is None:
            while len(self._sources) >= self.max_sources:
                self._sources.popitem(last=False)
            sw = _SourceWindow()
            self._sources[pkt.src_ip] = sw
        else:
            self._sources.move_to_end(pkt.src_ip)

        now = pkt.timestamp
        cutoff = now - self.window_s
        while sw.timestamps and sw.timestamps[0] < cutoff:
            sw.timestamps.popleft()
        while sw.byte_events and sw.byte_events[0][0] < cutoff:
            sw.byte_events.popleft()

        sw.timestamps.append(now)
        sw.byte_events.append((now, pkt.length))
        if pkt.dst_port is not None:
            if len(sw.dst_ports) < 2048:
                sw.dst_ports.add(pkt.dst_port)
        if len(sw.dst_hosts) < 1024:
            sw.dst_hosts.add(pkt.dst_ip)
        if "S" in (pkt.tcp_flags or "") and "A" not in (pkt.tcp_flags or ""):
            sw.syn_count += 1

        alerts: List[BehavioralAnomaly] = []

        def emit(rule: str, severity: str, score: float, reason: str, evidence: Dict[str, Any]) -> None:
            last_t = sw.last_alert_by_rule.get(rule, 0.0)
            if now - last_t < self.alert_cooldown_s:
                return
            sw.last_alert_by_rule[rule] = now
            flow.flagged_rule = rule
            flow.flagged_reason = reason
            alerts.append(
                BehavioralAnomaly(
                    event_id=str(uuid.uuid4()),
                    timestamp=now,
                    tenant_id=tenant_id,
                    rule=rule,
                    severity=severity,
                    src_ip=pkt.src_ip,
                    dst_ip=pkt.dst_ip,
                    flow_id=pkt.flow_id,
                    protocol=pkt.protocol,
                    threat_score=round(min(1.0, max(0.0, score)), 4),
                    detection_source="behavioral",
                    explanation=reason,
                    evidence=evidence,
                )
            )

        if sw.syn_count >= self.syn_scan_threshold and len(sw.dst_ports) >= 4:
            emit(
                "tcp_syn_scan",
                "HIGH",
                0.82,
                f"SYN scan pattern: {sw.syn_count} SYNs across {len(sw.dst_ports)} ports from {pkt.src_ip}",
                {"syn_count": sw.syn_count, "unique_dst_ports": len(sw.dst_ports)},
            )

        if len(sw.dst_ports) >= self.port_scan_threshold:
            emit(
                "port_scan",
                "HIGH",
                0.80,
                f"Port scan: {len(sw.dst_ports)} unique destination ports from {pkt.src_ip}",
                {"unique_dst_ports": len(sw.dst_ports)},
            )

        if len(sw.timestamps) >= self.conn_rate_threshold:
            emit(
                "high_connection_rate",
                "MEDIUM",
                0.68,
                f"High packet/connection rate: {len(sw.timestamps)} packets in {self.window_s:.0f}s from {pkt.src_ip}",
                {"packets_in_window": len(sw.timestamps), "window_s": self.window_s},
            )

        if len(sw.dst_hosts) >= self.host_diversity_threshold:
            emit(
                "excessive_destination_diversity",
                "MEDIUM",
                0.65,
                f"High destination diversity: {len(sw.dst_hosts)} unique hosts targeted by {pkt.src_ip}",
                {"unique_dst_hosts": len(sw.dst_hosts)},
            )

        window_bytes = sum(b for _, b in sw.byte_events)
        if window_bytes >= self.burst_bytes_threshold:
            emit(
                "abnormal_traffic_burst",
                "MEDIUM",
                0.70,
                f"Traffic burst: {window_bytes:,} bytes in {self.window_s:.0f}s from {pkt.src_ip}",
                {"bytes_in_window": window_bytes, "window_s": self.window_s},
            )

        return alerts

    def expire_idle(self, now: Optional[float] = None) -> int:
        ts = time.time() if now is None else now
        cutoff = ts - self.idle_timeout_s
        expired = 0
        while self._flows:
            fid, flow = next(iter(self._flows.items()))
            if flow.last_seen < cutoff:
                self._flows.popitem(last=False)
                expired += 1
                self.total_flows_expired += 1
            else:
                break
        return expired

    def get_flows(self, limit: int = 100) -> List[FlowSummary]:
        items = list(self._flows.values())[-max(1, limit) :]
        items.reverse()
        return [f.to_summary() for f in items]

    def summary_counts(self) -> Tuple[int, int, int]:
        total = len(self._flows)
        anomalous = sum(1 for f in self._flows.values() if f.flagged_rule is not None)
        return total, total - anomalous, anomalous


def extract_cicids_78_features(flow: FlowSummary) -> Tuple[Optional[Dict[str, float]], str]:
    """Fail-closed adapter for the 78-feature CICIDS production contract.

    Packet metadata capture alone does not reliably expose all 78 CICIDS training
    features (e.g., active/idle window distributions, TCP window sizes, subflow bulk
    metrics, exact header-length duplicates). Rather than fabricating zero values, this
    adapter explicitly fails closed with status='insufficient_telemetry'.
    """
    return None, "insufficient_telemetry:metadata_only_capture_cannot_satisfy_cicids_prod_78_v1"
