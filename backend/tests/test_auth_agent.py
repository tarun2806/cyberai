import pytest
import time
from unittest.mock import MagicMock, AsyncMock, patch
from app.agents.auth_agent import AuthAgent


@pytest.fixture
def auth_agent():
    agent = AuthAgent()
    # Mock Redis to keep tests isolated and fast
    agent.redis_mgr = MagicMock()
    agent.redis_mgr.is_alive.return_value = True
    agent.redis_mgr.client = AsyncMock()
    return agent


# ---------------------------------------------------------------------------
# BRUTE FORCE TESTS
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auth_agent_clean_single_failure(auth_agent):
    """1 failure — below threshold → CLEAN with minor score."""
    auth_agent.redis_mgr.client.zcard.return_value = 1
    auth_agent.redis_mgr.client.zrange.return_value = ["123456:user1"]

    event = {
        "source_ip": "192.168.1.1",
        "account": "user1",
        "success": False,
        "event_type": "LOGIN_FAILURE",
        "timestamp": time.time()
    }

    result = await auth_agent.decide(auth_agent.observe(event))

    assert result["status"] == "CLEAN"
    assert result["threat_score"] < 0.5
    assert result["evidence"]["failure_count"] == 1


@pytest.mark.asyncio
async def test_auth_agent_brute_force_threshold(auth_agent):
    """Exactly at threshold failures → BRUTE_FORCE."""
    auth_agent.redis_mgr.client.zcard.return_value = auth_agent.bf_threshold
    # Only 1 unique account — not a spray attack
    auth_agent.redis_mgr.client.zrange.return_value = ["123456:admin"]

    event = {
        "source_ip": "192.168.1.2",
        "account": "admin",
        "success": False,
        "event_type": "LOGIN_FAILURE"
    }

    result = await auth_agent.decide(auth_agent.observe(event))

    assert result["status"] == "MALICIOUS"
    assert result["threat_score"] >= 0.75
    assert "BRUTE_FORCE" in result["explanation"]
    assert result["evidence"]["attack_type"] == "BRUTE_FORCE"
    assert result["evidence"]["failure_count"] == auth_agent.bf_threshold


@pytest.mark.asyncio
async def test_auth_agent_brute_force_boundary_below(auth_agent):
    """One below threshold → CLEAN, not MALICIOUS."""
    auth_agent.redis_mgr.client.zcard.return_value = auth_agent.bf_threshold - 1
    auth_agent.redis_mgr.client.zrange.return_value = ["1:user1"]

    event = {
        "source_ip": "10.0.0.1",
        "account": "user1",
        "success": False,
        "event_type": "LOGIN_FAILURE"
    }

    result = await auth_agent.decide(auth_agent.observe(event))
    assert result["status"] == "CLEAN"


# ---------------------------------------------------------------------------
# CREDENTIAL ATTACK (PASSWORD SPRAY) TESTS
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auth_agent_password_spray(auth_agent):
    """20 unique accounts targeted from same IP → CREDENTIAL_ATTACK."""
    mock_records = [f"12345:user{i}" for i in range(20)]
    auth_agent.redis_mgr.client.zrange.return_value = mock_records

    event = {
        "source_ip": "10.0.0.5",
        "account": "user20",
        "success": False,
        "event_type": "LOGIN_FAILURE"
    }

    result = await auth_agent.decide(auth_agent.observe(event))

    assert result["status"] == "MALICIOUS"
    assert result["threat_score"] == 0.95
    assert "CREDENTIAL_ATTACK" in result["explanation"]
    assert "Password Spraying" in result["explanation"]
    assert result["evidence"]["attack_type"] == "CREDENTIAL_ATTACK"
    assert result["evidence"]["unique_accounts_targeted"] == 20


@pytest.mark.asyncio
async def test_auth_agent_spray_boundary_below(auth_agent):
    """Unique accounts just below spray threshold → not CREDENTIAL_ATTACK."""
    mock_records = [f"12345:user{i}" for i in range(auth_agent.ps_threshold - 1)]
    auth_agent.redis_mgr.client.zrange.return_value = mock_records
    auth_agent.redis_mgr.client.zcard.return_value = auth_agent.bf_threshold - 1

    event = {
        "source_ip": "10.0.0.6",
        "account": "user99",
        "success": False,
        "event_type": "LOGIN_FAILURE"
    }

    result = await auth_agent.decide(auth_agent.observe(event))
    assert "CREDENTIAL_ATTACK" not in result.get("explanation", "")
    assert result["status"] == "CLEAN"


# ---------------------------------------------------------------------------
# SUCCESS RESET TEST
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auth_agent_success_clears_failures(auth_agent):
    """Successful login clears the brute force Redis key."""
    event = {
        "source_ip": "192.168.1.1",
        "account": "user1",
        "success": True,
        "event_type": "LOGIN_SUCCESS"
    }

    result = await auth_agent.decide(auth_agent.observe(event))

    assert result["status"] == "CLEAN"
    assert result["threat_score"] == 0.0
    auth_agent.redis_mgr.client.delete.assert_called_once()


# ---------------------------------------------------------------------------
# EDGE CASE TESTS
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auth_agent_empty_data(auth_agent):
    """Empty input → CLEAN, no crash."""
    result = await auth_agent.decide({})
    assert result["status"] == "CLEAN"
    assert result["threat_score"] == 0.0


@pytest.mark.asyncio
async def test_auth_agent_redis_down_produces_degraded(auth_agent):
    """Redis unavailable → DEGRADED status, threat_score=0, no false detection."""
    auth_agent.redis_mgr.is_alive.return_value = False

    event = {
        "source_ip": "192.168.1.10",
        "account": "admin",
        "success": False,
        "event_type": "LOGIN_FAILURE"
    }

    result = await auth_agent.decide(auth_agent.observe(event))

    # Must NOT produce a detection — Redis state is unknown
    assert result["status"] == "DEGRADED"
    assert result["threat_score"] == 0.0
    assert result["confidence"] == 0.0
    # Must NOT claim BRUTE_FORCE or CREDENTIAL_ATTACK
    assert "BRUTE_FORCE" not in result.get("explanation", "")
    assert "CREDENTIAL_ATTACK" not in result.get("explanation", "")


# ---------------------------------------------------------------------------
# FALSE POSITIVE TESTS
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_auth_agent_false_positive_forgot_password(auth_agent):
    """User forgot password 3 times → well below threshold → CLEAN."""
    auth_agent.redis_mgr.client.zcard.return_value = 3
    auth_agent.redis_mgr.client.zrange.return_value = ["1:myuser"]

    event = {
        "source_ip": "203.0.113.1",
        "account": "myuser",
        "success": False,
        "event_type": "LOGIN_FAILURE"
    }

    result = await auth_agent.decide(auth_agent.observe(event))
    # 3 < threshold of 5 → must be CLEAN
    assert result["status"] == "CLEAN"
    # Score should be very low
    assert result["threat_score"] < 0.5


@pytest.mark.asyncio
async def test_auth_agent_false_positive_office_logins(auth_agent):
    """Many employees logging in successfully → always CLEAN."""
    event = {
        "source_ip": "192.168.0.1",  # Corporate NAT
        "account": "employee55",
        "success": True,
        "event_type": "LOGIN_SUCCESS"
    }

    result = await auth_agent.decide(auth_agent.observe(event))
    assert result["status"] == "CLEAN"
    # Success path must clear failures, not record them
    auth_agent.redis_mgr.client.delete.assert_called_once()
    assert not auth_agent.redis_mgr.client.zadd.called
