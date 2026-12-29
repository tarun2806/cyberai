"""Unit & integration tests for metadata-only network packet capture and flow anomaly detection."""
from __future__ import annotations

import time
import uuid

import pytest

from app.services.network_capture import (
    CaptureState,
    FlowAggregator,
    NetworkCaptureService,
    PacketMetadata,
    canonical_flow_key,
    check_capture_capabilities,
    discover_interfaces,
    extract_cicids_78_features,
)


def _pkt(
    src_ip: str = "10.0.0.1",
    dst_ip: str = "10.0.0.2",
    src_port: int | None = 54321,
    dst_port: int | None = 443,
    protocol: str = "TCP",
    length: int = 120,
    tcp_flags: str = "A",
    ts: float | None = None,
    ip_version: int = 4,
) -> PacketMetadata:
    fid, direction = canonical_flow_key(src_ip, dst_ip, src_port, dst_port, protocol)
    return PacketMetadata(
        event_id=str(uuid.uuid4()),
        timestamp=time.time() if ts is None else ts,
        interface="lo0",
        src_ip=src_ip,
        dst_ip=dst_ip,
        src_port=src_port,
        dst_port=dst_port,
        protocol=protocol,
        length=length,
        tcp_flags=tcp_flags,
        direction=direction,
        flow_id=fid,
        ip_version=ip_version,
    )


def test_canonical_flow_key_bidirectional_symmetry_ipv4_and_ipv6():
    f1, d1 = canonical_flow_key("10.0.0.1", "10.0.0.2", 12345, 443, "TCP")
    f2, d2 = canonical_flow_key("10.0.0.2", "10.0.0.1", 443, 12345, "TCP")
    assert f1 == f2
    assert {d1, d2} == {"forward", "backward"}

    v6_1, _ = canonical_flow_key("::1", "fe80::1", 5353, 5353, "UDP")
    v6_2, _ = canonical_flow_key("fe80::1", "::1", 5353, 5353, "UDP")
    assert v6_1 == v6_2


def test_flow_aggregation_counts_and_iat():
    agg = FlowAggregator(max_flows=32, idle_timeout_s=60.0)
    base = 1000.0
    agg.ingest(_pkt(length=100, tcp_flags="S", ts=base), tenant_id="t-a")
    agg.ingest(_pkt(src_ip="10.0.0.2", dst_ip="10.0.0.1", src_port=443, dst_port=54321, length=200, tcp_flags="SA", ts=base + 0.05), tenant_id="t-a")
    agg.ingest(_pkt(length=300, tcp_flags="A", ts=base + 0.15), tenant_id="t-a")

    flows = agg.get_flows()
    assert len(flows) == 1
    f = flows[0]
    assert f.fwd_packets == 2 and f.bwd_packets == 1
    assert f.fwd_bytes == 400 and f.bwd_bytes == 200
    assert f.syn_count == 1 and f.ack_count == 2
    assert f.pkt_len_min == 100 and f.pkt_len_max == 300
    assert f.iat_mean_ms > 0.0
    assert f.detection_status == "normal"


def test_ml_adapter_fails_closed_on_metadata_only():
    agg = FlowAggregator()
    agg.ingest(_pkt(), tenant_id="t-a")
    flow = agg.get_flows()[0]
    feats, reason = extract_cicids_78_features(flow)
    assert feats is None
    assert "insufficient_telemetry" in reason


def test_syn_and_port_scan_behavioral_detection():
    agg = FlowAggregator(syn_scan_threshold=5, port_scan_threshold=6, alert_cooldown_s=60.0)
    base = 2000.0
    emitted = []
    for port in range(1, 10):
        emitted.extend(
            agg.ingest(_pkt(dst_port=port, tcp_flags="S", ts=base + port * 0.1), tenant_id="t-scan")
        )
    rules = {a.rule for a in emitted}
    assert "tcp_syn_scan" in rules
    assert "port_scan" in rules
    assert all(a.detection_source == "behavioral" for a in emitted)


def test_high_connection_rate_and_burst_detection():
    agg = FlowAggregator(conn_rate_threshold=10, burst_bytes_threshold=5000, alert_cooldown_s=60.0)
    base = 3000.0
    emitted = []
    for i in range(12):
        emitted.extend(agg.ingest(_pkt(length=600, ts=base + i * 0.05), tenant_id="t-burst"))
    rules = {a.rule for a in emitted}
    assert "high_connection_rate" in rules
    assert "abnormal_traffic_burst" in rules


def test_flow_expiration_and_bounded_max_flows():
    agg = FlowAggregator(max_flows=16, idle_timeout_s=5.0)
    for i in range(25):
        agg.ingest(_pkt(dst_port=1000 + i, ts=100.0 + i * 0.01), tenant_id="t-b")
    assert len(agg.get_flows(limit=100)) <= 16
    expired = agg.expire_idle(now=200.0)
    assert expired >= 1
    assert len(agg.get_flows()) == 0


def test_capture_service_discovery_capabilities_and_queue_drops():
    ifaces = discover_interfaces()
    assert isinstance(ifaces, list)
    caps = check_capture_capabilities()
    assert caps["payload_capture"] is False
    assert caps["ml_from_metadata_only"] is False
    assert caps["behavioral_detection"] is True

    svc = NetworkCaptureService(max_queue_size=2)
    p = _pkt()
    svc._enqueue_packet(p)
    svc._enqueue_packet(p)
    svc._enqueue_packet(p)  # must drop cleanly without blocking
    assert svc.get_stats().capture_drops == 1


def test_capture_service_tenant_isolation_and_invalid_interface():
    svc = NetworkCaptureService()
    with pytest.raises(ValueError, match="not available"):
        svc.start(interface="nonexistent_iface_99", tenant_id="tenant-a")

    svc._owner_tenant_id = "tenant-a"
    svc.ingest_packet_metadata(_pkt(dst_port=22, tcp_flags="S"), tenant_id="tenant-a")
    assert len(svc.get_recent_packets(tenant_id="tenant-a")) == 1
    assert svc.get_recent_packets(tenant_id="tenant-b") == []
    assert svc.get_flows(tenant_id="tenant-b") == []
    assert svc.get_anomalies(tenant_id="tenant-b") == []
    assert svc.get_stats(tenant_id="tenant-b").captured_packets == 0

    with pytest.raises(PermissionError):
        svc.stop(tenant_id="tenant-b")


def test_capture_service_never_simulates_when_backend_or_permission_missing():
    ifaces = discover_interfaces()
    if not ifaces:
        pytest.skip("No network interfaces discovered")
    svc = NetworkCaptureService()
    caps = check_capture_capabilities()
    if caps["can_capture"]:
        pytest.skip("Environment has live capture permissions; skip unprivileged check")
    status = svc.start(interface=ifaces[0].name, tenant_id="tenant-a")
    assert status["state"] in (CaptureState.ERROR.value, CaptureState.PERMISSION_DENIED.value)
    assert status["state"] != CaptureState.RUNNING.value
    assert svc.get_stats().captured_packets == 0
