"""Tests for the SDK decorators module."""

import pytest
from src.sdk.decorators import task, agent, on_event


class TestTaskDecorator:
    """Tests for the @task decorator."""

    @pytest.mark.asyncio
    async def test_async_task(self):
        """Async functions should work normally."""

        @task(name="async-task")
        async def my_async_task(x: int) -> int:
            return x * 2

        result = await my_async_task(21)
        assert result == 42

    @pytest.mark.asyncio
    async def test_sync_task(self):
        """Sync functions should not raise TypeError from await."""

        @task(name="sync-task")
        def my_sync_task(x: int) -> int:
            return x * 2

        result = await my_sync_task(21)
        assert result == 42

    @pytest.mark.asyncio
    async def test_task_timeout(self):
        """Timeout should still work for sync tasks."""

        import time

        @task(name="slow-task", timeout=1)
        def slow_sync_task():
            time.sleep(5)
            return "done"

        with pytest.raises(TimeoutError, match="slow-task timed out after"):
            await slow_sync_task()
