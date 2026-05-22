"""Tests for the SDK client module."""

import pytest
from src.sdk.client import OrchestratorClient


class TestOrchestratorClient:
    def test_register_agent_blank_name_raises_value_error(self):
        client = OrchestratorClient(base_url="http://test.local", api_key="test-key")
        with pytest.raises(ValueError, match="agent name must not be blank"):
            client.register_agent(name="", agent_type="worker")

    def test_register_agent_whitespace_name_raises_value_error(self):
        client = OrchestratorClient(base_url="http://test.local", api_key="test-key")
        with pytest.raises(ValueError, match="agent name must not be blank"):
            client.register_agent(name="   ", agent_type="worker")

    def test_register_agent_none_name_raises_value_error(self):
        client = OrchestratorClient(base_url="http://test.local", api_key="test-key")
        with pytest.raises(ValueError, match="agent name must not be blank"):
            client.register_agent(name=None, agent_type="worker")

    def test_register_agent_valid_name_does_not_raise(self, monkeypatch):
        client = OrchestratorClient(base_url="http://test.local", api_key="test-key")

        def mock_request(method, path, data):
            return {"id": "agent-123"}

        monkeypatch.setattr(client, "_request", mock_request)
        result = client.register_agent(name="test-agent", agent_type="worker")
        assert result["id"] == "agent-123"
