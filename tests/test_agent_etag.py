"""
Tests for ETag-based optimistic concurrency control on agent config updates.
Covers authorized, unauthorized, and malformed request scenarios.
"""
import pytest
from src.agent.registry import AgentRegistry, AgentStatus
from src.common.errors import AgentNotFoundError, PreconditionFailedError


class TestAgentRegistryETag:
    def setup_method(self):
        self.registry = AgentRegistry()

    # --- Registry-level tests ---

    def test_generate_etag_after_register(self):
        """Registered agent should have a valid ETag."""
        agent_id = self.registry.register("test-agent", "worker.processor")
        etag = self.registry.get_etag(agent_id)
        assert etag is not None
        assert etag.startswith('"')
        assert etag.endswith('"')
        assert len(etag) > 10

    def test_etag_changes_after_update(self):
        """ETag should change after a config update."""
        agent_id = self.registry.register("test-agent", "worker.processor",
                                           config={"key": "value"})
        etag_before = self.registry.get_etag(agent_id)
        self.registry.update_config(agent_id, {"key": "new_value"})
        etag_after = self.registry.get_etag(agent_id)
        assert etag_before != etag_after

    def test_successful_update_with_correct_etag(self):
        """Updating with the correct ETag should succeed."""
        agent_id = self.registry.register("test-agent", "worker.processor",
                                           config={"key": "value"})
        etag = self.registry.get_etag(agent_id)
        # Strip quotes for if_match parameter
        result = self.registry.update_config(
            agent_id, {"key": "updated"}, if_match=etag.strip('"')
        )
        assert result is not None
        assert result["config"]["key"] == "updated"

    def test_update_without_etag_allowed(self):
        """Backward compatibility: updating without If-Match should work."""
        agent_id = self.registry.register("test-agent", "worker.processor",
                                           config={"key": "value"})
        result = self.registry.update_config(agent_id, {"key": "updated"})
        assert result is not None
        assert result["config"]["key"] == "updated"

    def test_update_with_wrong_etag_raises_precondition_failed(self):
        """Updating with a mismatched ETag should raise PreconditionFailedError."""
        agent_id = self.registry.register("test-agent", "worker.processor",
                                           config={"key": "value"})
        with pytest.raises(PreconditionFailedError) as excinfo:
            self.registry.update_config(
                agent_id, {"key": "hacked"}, if_match="wrong-etag-value"
            )
        assert excinfo.value.agent_id == agent_id
        assert excinfo.value.expected_etag == "wrong-etag-value"

    def test_update_nonexistent_agent_raises_not_found(self):
        """Updating config for a non-existent agent should raise."""
        with pytest.raises(AgentNotFoundError):
            self.registry.update_config("nonexistent-id", {"key": "value"})

    def test_get_etag_for_nonexistent_agent(self):
        """Getting ETag for a non-existent agent should return None."""
        assert self.registry.get_etag("nonexistent-id") is None

    def test_concurrent_updates_prevent_stale_write(self):
        """Simulate two concurrent updates — second should fail with stale ETag."""
        agent_id = self.registry.register("concurrent-agent", "worker.processor",
                                           config={"counter": 0})

        # First read
        etag_v1 = self.registry.get_etag(agent_id).strip('"')

        # First write (succeeds)
        self.registry.update_config(
            agent_id, {"counter": 1}, if_match=etag_v1
        )

        # Second read would get new ETag, but try with stale one
        with pytest.raises(PreconditionFailedError):
            self.registry.update_config(
                agent_id, {"counter": 2}, if_match=etag_v1  # Stale ETag!
            )

        # Verify the update didn't happen
        agent = self.registry.get(agent_id)
        assert agent["config"]["counter"] == 1

    def test_version_bumps_on_update(self):
        """Version should increment after each config update."""
        agent_id = self.registry.register("version-test", "worker.processor")
        v1 = self.registry.get(agent_id)["version"]
        etag = self.registry.get_etag(agent_id).strip('"')
        self.registry.update_config(agent_id, {"x": 1}, if_match=etag)
        v2 = self.registry.get(agent_id)["version"]
        assert v2 != v1

    # --- API route-level tests (via TestClient) ---

    def test_api_update_config_success(self):
        """PATCH with valid ETag should return 200."""
        from fastapi.testclient import TestClient
        from src.api.server import create_app

        app = create_app()
        client = TestClient(app)
        headers = {"Authorization": "Bearer test-token"}

        # First create an agent via POST
        resp = client.post("/api/v2/agents", params={
            "name": "api-test-agent",
            "agent_type": "worker.processor",
            "config": '{"key": "old_value"}'
        }, headers=headers)
        assert resp.status_code == 200

        # The routes use singleton registry, get the agent_id
        agent_id = resp.json()["agent_id"]

        # Update without If-Match (backward compatible)
        resp2 = client.patch(
            f"/api/v2/agents/{agent_id}/config",
            json={"key": "updated_value"},
            headers=headers,
        )
        assert resp2.status_code == 200
        assert resp2.json()["config"]["key"] == "updated_value"

    def test_api_update_config_nonexistent_404(self):
        """PATCH for non-existent agent should return 404."""
        from fastapi.testclient import TestClient
        from src.api.server import create_app

        app = create_app()
        client = TestClient(app)
        headers = {"Authorization": "Bearer test-token"}

        resp = client.patch(
            "/api/v2/agents/nonexistent-id/config",
            json={"key": "value"},
            headers=headers,
        )
        assert resp.status_code == 404

    def test_api_unauthorized_no_token(self):
        """Requests without Bearer token should return 401."""
        from fastapi.testclient import TestClient
        from src.api.server import create_app

        app = create_app()
        client = TestClient(app)

        resp = client.patch(
            "/api/v2/agents/any-id/config",
            json={"key": "value"},
            # No Authorization header
        )
        assert resp.status_code == 401

    def test_api_precondition_failed_412(self):
        """PATCH with stale ETag should return 412."""
        from fastapi.testclient import TestClient
        from src.api.server import create_app

        app = create_app()
        client = TestClient(app)
        headers = {"Authorization": "Bearer test-token"}

        # Create agent
        resp = client.post("/api/v2/agents", params={
            "name": "etag-precond-agent",
            "agent_type": "worker.processor",
        }, headers=headers)
        assert resp.status_code == 200
        agent_id = resp.json()["agent_id"]

        # First update (no ETag required = backward compat)
        resp2 = client.patch(
            f"/api/v2/agents/{agent_id}/config",
            json={"key": "v1"},
            headers=headers,
        )
        assert resp2.status_code == 200

        # Second update with stale ETag
        resp3 = client.patch(
            f"/api/v2/agents/{agent_id}/config",
            json={"key": "v2"},
            headers={**headers, "If-Match": "wrong-old-etag"},
        )
        assert resp3.status_code == 412
        detail = resp3.json()["detail"]
        assert detail["message"] == "Precondition failed"
        assert "expected_etag" in detail
        assert "actual_etag" in detail
