"""
Phase 4B.1: Core Containerization & Multi-Stage Dockerfiles Tests.

Verifies:
- Backend Dockerfile multi-stage structure, non-root user, Gunicorn/Uvicorn startup, configurable workers, healthcheck, artifact strategy.
- Frontend Dockerfile multi-stage structure, npm ci, standalone Next.js runner, non-root user, healthcheck.
- .dockerignore exclusions for security and layer optimization.
- Lack of hardcoded secrets or production credentials in container configurations.
"""

import os
import re
import pytest

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")


class TestBackendDockerfile:
    """Verify backend Dockerfile architecture and security specifications."""

    @pytest.fixture(autouse=True)
    def setup_path(self):
        self.dockerfile_path = os.path.join(BACKEND_DIR, "Dockerfile")

    def test_backend_dockerfile_exists(self):
        """backend/Dockerfile must exist and be non-empty."""
        assert os.path.isfile(self.dockerfile_path), "backend/Dockerfile is missing"
        assert os.path.getsize(self.dockerfile_path) > 100, "backend/Dockerfile is empty"

    def test_backend_multistage_build(self):
        """backend/Dockerfile must use multi-stage build (builder and runner)."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        from_lines = [line for line in content.splitlines() if line.strip().startswith("FROM ")]
        assert len(from_lines) >= 2, "backend/Dockerfile must have at least 2 stages (builder and runner)"
        assert " AS builder" in content, "backend/Dockerfile missing builder stage"
        assert " AS runner" in content, "backend/Dockerfile missing runner stage"

    def test_backend_non_root_user(self):
        """backend/Dockerfile must create and run as non-root user 'cyberai'."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "cyberai" in content, "backend/Dockerfile must create 'cyberai' non-root user"
        assert "USER cyberai" in content, "backend/Dockerfile must switch to USER cyberai"
        assert not re.search(r"USER\s+root\b(?![^#]*\n\s*USER\s+cyberai)", content), \
            "backend/Dockerfile final user must not be root"

    def test_backend_gunicorn_uvicorn_command(self):
        """backend/Dockerfile must use Gunicorn with UvicornWorker."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "gunicorn" in content, "backend/Dockerfile must reference gunicorn"
        assert "uvicorn.workers.UvicornWorker" in content or "UvicornWorker" in content, \
            "backend/Dockerfile must use UvicornWorker"

    def test_backend_configurable_workers(self):
        """backend/Dockerfile must support WEB_CONCURRENCY environment variable."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "WEB_CONCURRENCY" in content, "backend/Dockerfile must support WEB_CONCURRENCY variable"

    def test_backend_artifact_mount_directory(self):
        """backend/Dockerfile must prepare /app/artifacts for read-only dynamic mounting."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "/app/artifacts" in content, "backend/Dockerfile must define /app/artifacts directory"

    def test_backend_healthcheck(self):
        """backend/Dockerfile must define a HEALTHCHECK targeting /api/health."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "HEALTHCHECK" in content, "backend/Dockerfile must define a HEALTHCHECK"
        assert "/api/health" in content, "backend/Dockerfile healthcheck must query /api/health"

    def test_backend_no_hardcoded_secrets(self):
        """backend/Dockerfile must not contain hardcoded production secrets or database URLs."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        # Check for obvious secret patterns in ENV statements
        env_lines = [line for line in content.splitlines() if line.strip().startswith("ENV ")]
        for line in env_lines:
            assert "postgresql://" not in line.lower(), "Hardcoded PostgreSQL connection string in Dockerfile ENV"
            assert "secret_key=" not in line.lower(), "Hardcoded secret key in Dockerfile ENV"
            assert "password=" not in line.lower(), "Hardcoded password in Dockerfile ENV"


class TestFrontendDockerfile:
    """Verify frontend Dockerfile architecture and security specifications."""

    @pytest.fixture(autouse=True)
    def setup_path(self):
        self.dockerfile_path = os.path.join(FRONTEND_DIR, "Dockerfile")

    def test_frontend_dockerfile_exists(self):
        """frontend/Dockerfile must exist and be non-empty."""
        assert os.path.isfile(self.dockerfile_path), "frontend/Dockerfile is missing"
        assert os.path.getsize(self.dockerfile_path) > 100, "frontend/Dockerfile is empty"

    def test_frontend_multistage_build(self):
        """frontend/Dockerfile must use multi-stage build (deps, builder, runner)."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        from_lines = [line for line in content.splitlines() if line.strip().startswith("FROM ")]
        assert len(from_lines) >= 3, "frontend/Dockerfile must have 3 stages (deps, builder, runner)"
        assert " AS deps" in content, "frontend/Dockerfile missing deps stage"
        assert " AS builder" in content, "frontend/Dockerfile missing builder stage"
        assert " AS runner" in content, "frontend/Dockerfile missing runner stage"

    def test_frontend_npm_ci_used(self):
        """frontend/Dockerfile must use npm ci for deterministic installation."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "npm ci" in content, "frontend/Dockerfile must use 'npm ci' instead of 'npm install'"

    def test_frontend_standalone_server(self):
        """frontend/Dockerfile must execute Next.js standalone server (node server.js)."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "server.js" in content, "frontend/Dockerfile must execute server.js"

    def test_frontend_non_root_user(self):
        """frontend/Dockerfile must run as non-root user 'nextjs'."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "nextjs" in content, "frontend/Dockerfile must create 'nextjs' non-root user"
        assert "USER nextjs" in content, "frontend/Dockerfile must switch to USER nextjs"

    def test_frontend_healthcheck(self):
        """frontend/Dockerfile must define a HEALTHCHECK."""
        with open(self.dockerfile_path, "r") as f:
            content = f.read()

        assert "HEALTHCHECK" in content, "frontend/Dockerfile must define a HEALTHCHECK"


class TestDockerIgnoreFiles:
    """Verify backend and frontend .dockerignore files."""

    def test_backend_dockerignore(self):
        """backend/.dockerignore must exclude git, tests, env, and artifacts."""
        path = os.path.join(BACKEND_DIR, ".dockerignore")
        assert os.path.isfile(path), "backend/.dockerignore is missing"

        with open(path, "r") as f:
            content = f.read()

        assert ".git" in content
        assert "__pycache__" in content
        assert ".env" in content
        assert "artifacts" in content, "backend/.dockerignore must exclude artifacts directory to avoid duplicating binaries in image"

    def test_frontend_dockerignore(self):
        """frontend/.dockerignore must exclude git, node_modules, .next, and env files."""
        path = os.path.join(FRONTEND_DIR, ".dockerignore")
        assert os.path.isfile(path), "frontend/.dockerignore is missing"

        with open(path, "r") as f:
            content = f.read()

        assert ".git" in content
        assert "node_modules" in content
        assert ".next" in content
        assert ".env" in content
