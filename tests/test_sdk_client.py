"""Tests for the SDK client."""
import pytest
import os
from src.sdk.client import OrchestratorClient


class TestOrchestratorClient:
    def test_missing_api_key_raises(self):
        """Verify that missing api_key raises a clear error."""
        client = OrchestratorClient(api_key="")
        with pytest.raises(ValueError, match="AO_API_KEY is not set"):
            client.list_agents()

    def test_api_key_from_env(self, monkeypatch):
        """Verify api_key is read from env var."""
        monkeypatch.setenv("AO_API_KEY", "env-test-key")
        client = OrchestratorClient()
        assert client.api_key == "env-test-key"

    def test_explicit_api_key_preferred(self):
        """Verify explicit api_key takes precedence over env."""
        os.environ["AO_API_KEY"] = "env-key"
        client = OrchestratorClient(api_key="explicit-key")
        assert client.api_key == "explicit-key"
        del os.environ["AO_API_KEY"]
