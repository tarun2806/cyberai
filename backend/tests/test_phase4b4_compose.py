"""
Phase 4B.4: Production Docker Compose & Nginx Orchestration Tests.

Static validation tests covering:
1. docker-compose.yml syntax and schema validity
2. Required services declaration (postgres, redis, migration, backend, frontend, nginx)
3. Secret isolation (env variable defaults used, no hardcoded production secrets)
4. Read-only ML artifact volume mount (./artifacts:/app/artifacts:ro)
5. Database migration execution ordering (backend depends on migration completion)
6. Nginx configuration (/ws/ WebSocket proxy headers: Upgrade & Connection)
7. Nginx security headers (X-Frame-Options, X-Content-Type-Options, X-XSS-Protection)
"""

import os
import yaml
import pytest

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
COMPOSE_PATH = os.path.join(REPO_ROOT, "docker-compose.yml")
NGINX_CONF_PATH = os.path.join(REPO_ROOT, "nginx", "nginx.conf")


def test_compose_yaml_valid_syntax():
    """docker-compose.yml must exist and be valid YAML."""
    assert os.path.isfile(COMPOSE_PATH), f"docker-compose.yml not found at {COMPOSE_PATH}"
    with open(COMPOSE_PATH, "r") as f:
        data = yaml.safe_load(f)
    assert isinstance(data, dict)
    assert "services" in data


def test_compose_services_declared():
    """docker-compose.yml must declare all required 6 production services."""
    with open(COMPOSE_PATH, "r") as f:
        data = yaml.safe_load(f)
    services = data.get("services", {})
    required = ["postgres", "redis", "migration", "backend", "frontend", "nginx"]
    for svc in required:
        assert svc in services, f"Required service '{svc}' missing from docker-compose.yml"


def test_compose_no_hardcoded_secrets():
    """docker-compose.yml must use environment variable placeholders for passwords."""
    with open(COMPOSE_PATH, "r") as f:
        content = f.read()

    # Password settings should be parameterised via environment syntax ${...}
    assert "${POSTGRES_PASSWORD" in content
    assert "${REDIS_PASSWORD" in content


def test_compose_backend_artifact_mount_is_readonly():
    """Backend service must mount ML artifacts in read-only mode (:ro)."""
    with open(COMPOSE_PATH, "r") as f:
        data = yaml.safe_load(f)

    backend = data["services"]["backend"]
    volumes = backend.get("volumes", [])
    has_ro_artifacts = any("artifacts" in v and ":ro" in v for v in volumes)
    assert has_ro_artifacts, "Backend service does not mount ./artifacts in read-only mode (:ro)"


def test_compose_migration_runs_before_backend():
    """Backend service must depend on migration service completion."""
    with open(COMPOSE_PATH, "r") as f:
        data = yaml.safe_load(f)

    backend = data["services"]["backend"]
    depends_on = backend.get("depends_on", {})
    assert "migration" in depends_on
    assert depends_on["migration"]["condition"] == "service_completed_successfully"


def test_nginx_config_contains_websocket_proxy():
    """nginx.conf must proxy /ws/ with WebSocket Upgrade headers."""
    assert os.path.isfile(NGINX_CONF_PATH), f"nginx.conf not found at {NGINX_CONF_PATH}"
    with open(NGINX_CONF_PATH, "r") as f:
        content = f.read()

    assert "location /ws/" in content
    assert "proxy_set_header Upgrade" in content
    assert 'proxy_set_header Connection "Upgrade";' in content or "proxy_set_header Connection $http_upgrade;" in content


def test_nginx_config_contains_security_headers():
    """nginx.conf must specify security headers."""
    with open(NGINX_CONF_PATH, "r") as f:
        content = f.read()

    assert "X-Frame-Options" in content
    assert "X-Content-Type-Options" in content
    assert "X-XSS-Protection" in content
