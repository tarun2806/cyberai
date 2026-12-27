import pytest
import time
from unittest.mock import MagicMock, AsyncMock
from app.core.port_scan_detector import PortScanDetector


@pytest.fixture
def detector():
    d = PortScanDetector()
    d.redis_mgr = MagicMock()
    d.redis_mgr.is_alive.return_value = True
    d.redis_mgr.client = AsyncMock()
    return d


def _make_vertical_entries(n_ports, source="10.0.0.1", dest_ip="192.168.1.1"):
    """Simulate stored ZSET entries for n_ports unique destination ports."""
    return [f"123456:{ dest_ip}:{p}" for p in range(8000, 8000 + n_ports)]


def _make_horizontal_entries(n_hosts, dest_port=22):
    """Simulate stored ZSET entries for n_hosts unique destination hosts."""
    return [f"123456:192.168.1.{i}" for i in range(1, n_hosts + 1)]


# ---------------------------------------------------------------------------
# VERTICAL SCAN TESTS
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_port_scan_vertical_above_threshold(detector):
    """Many unique ports to same host → PORT_SCAN VERTICAL."""
    # vertical threshold default = 15
    detector.redis_mgr.client.zrange.side_effect = [
        _make_vertical_entries(20),  # vertical key → 20 unique ports
        []  # horizontal key → 0 unique hosts
    ]

    result = await detector.analyze("10.0.0.1", {
        "source_ip": "10.0.0.1",
        "destination_ip": "192.168.1.1",
        "destination_port": 8019
    })

    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["scan_type"] == "VERTICAL"
    assert result["evidence"]["attack_type"] == "PORT_SCAN"
    assert result["evidence"]["unique_ports"] == 20
    assert result["threat_score"] >= 0.75
    assert result["confidence"] > 0.7


@pytest.mark.asyncio
async def test_port_scan_vertical_below_threshold(detector):
    """Few unique ports → CLEAN."""
    detector.redis_mgr.client.zrange.side_effect = [
        _make_vertical_entries(5),   # 5 unique ports — below 15
        []
    ]

    result = await detector.analyze("10.0.0.1", {
        "source_ip": "10.0.0.1",
        "destination_ip": "192.168.1.1",
        "destination_port": 8004
    })

    assert result["status"] == "CLEAN"
    assert result["threat_score"] < 0.5


@pytest.mark.asyncio
async def test_port_scan_vertical_boundary(detector):
    """Exactly at threshold → MALICIOUS."""
    detector.redis_mgr.client.zrange.side_effect = [
        _make_vertical_entries(detector.vertical_threshold),
        []
    ]

    result = await detector.analyze("10.0.0.5", {
        "source_ip": "10.0.0.5",
        "destination_ip": "192.168.1.1",
        "destination_port": 9000
    })

    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["scan_type"] == "VERTICAL"


# ---------------------------------------------------------------------------
# HORIZONTAL SCAN TESTS
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_port_scan_horizontal_above_threshold(detector):
    """Same port, many hosts → PORT_SCAN HORIZONTAL."""
    detector.redis_mgr.client.zrange.side_effect = [
        _make_vertical_entries(3),             # vertical: only 3 ports (not a vertical scan)
        _make_horizontal_entries(15, 22)       # horizontal: 15 unique hosts on port 22
    ]

    result = await detector.analyze("10.0.0.1", {
        "source_ip": "10.0.0.1",
        "destination_ip": "192.168.1.15",
        "destination_port": 22
    })

    assert result["status"] == "MALICIOUS"
    assert result["evidence"]["scan_type"] == "HORIZONTAL"
    assert result["evidence"]["unique_hosts"] == 15
    assert result["evidence"]["destination_port"] == 22


@pytest.mark.asyncio
async def test_port_scan_horizontal_below_threshold(detector):
    """Few unique hosts → CLEAN."""
    detector.redis_mgr.client.zrange.side_effect = [
        _make_vertical_entries(2),
        _make_horizontal_entries(3, 22)  # only 3 hosts — below 10
    ]

    result = await detector.analyze("10.0.0.1", {
        "source_ip": "10.0.0.1",
        "destination_ip": "192.168.1.3",
        "destination_port": 22
    })

    assert result["status"] == "CLEAN"


# ---------------------------------------------------------------------------
# EDGE CASES
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_port_scan_no_destination_port(detector):
    """No destination_port in features → skipped gracefully."""
    result = await detector.analyze("10.0.0.1", {"source_ip": "10.0.0.1"})

    assert result["status"] == "CLEAN"
    assert result["threat_score"] == 0.0
    # Redis should not be called
    assert not detector.redis_mgr.client.zadd.called


@pytest.mark.asyncio
async def test_port_scan_empty_features(detector):
    """Empty features → skipped, no crash."""
    result = await detector.analyze("10.0.0.1", {})
    assert result["status"] == "CLEAN"


@pytest.mark.asyncio
async def test_port_scan_redis_down_produces_degraded(detector):
    """Redis unavailable → DEGRADED, no detection."""
    detector.redis_mgr.is_alive.return_value = False

    result = await detector.analyze("10.0.0.1", {
        "source_ip": "10.0.0.1",
        "destination_ip": "192.168.1.1",
        "destination_port": 8080
    })

    assert result["status"] == "DEGRADED"
    assert result["threat_score"] == 0.0
    assert result["confidence"] == 0.0
    assert "REDIS_UNAVAILABLE" in str(result.get("evidence", {}))
    assert "PORT_SCAN" not in result.get("explanation", "")


# ---------------------------------------------------------------------------
# FALSE POSITIVE TESTS
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_port_scan_false_positive_web_browser(detector):
    """Normal web browser connects to port 80, 443, 53 — far below threshold."""
    detector.redis_mgr.client.zrange.side_effect = [
        _make_vertical_entries(3),  # HTTP, HTTPS, DNS = 3 unique ports
        []
    ]

    result = await detector.analyze("10.0.0.1", {
        "source_ip": "10.0.0.1",
        "destination_ip": "93.184.216.34",
        "destination_port": 443
    })

    assert result["status"] == "CLEAN"


@pytest.mark.asyncio
async def test_port_scan_false_positive_admin_multiple_services(detector):
    """Admin connecting to SSH+RDP+HTTP = 3 services, all CLEAN."""
    detector.redis_mgr.client.zrange.side_effect = [
        _make_vertical_entries(3),  # 22 + 3389 + 80 = 3 ports
        []
    ]

    result = await detector.analyze("10.1.1.100", {
        "source_ip": "10.1.1.100",
        "destination_ip": "10.0.0.5",
        "destination_port": 3389
    })

    assert result["status"] == "CLEAN"
    assert result["threat_score"] < 0.3
