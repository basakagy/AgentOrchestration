"""Tests for the AgentSandbox module."""

import os
import stat
import pytest
from src.agent.sandbox import AgentSandbox


class TestAgentSandbox:
    def test_create_sandbox_restrictive_permissions(self, tmp_path):
        """Sandbox directories should be owner-only accessible (0o700)."""
        sandbox = AgentSandbox(base_path=str(tmp_path))
        path = sandbox.create("test-agent-123")
        assert path.exists()
        mode = stat.S_IMODE(os.stat(path).st_mode)
        assert mode == 0o700, f"Expected 0o700, got {oct(mode)}"

    def test_create_sandbox_works(self, tmp_path):
        """Sandbox create returns a valid path."""
        sandbox = AgentSandbox(base_path=str(tmp_path))
        path = sandbox.create("test-agent-456")
        assert path.exists()
        assert path.is_dir()
        assert path.name == "test-agent-456"
