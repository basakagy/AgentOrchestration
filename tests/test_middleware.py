"""Tests for API middleware components."""

import pytest
from unittest.mock import AsyncMock
from starlette.requests import Request
from starlette.responses import JSONResponse

from src.api.middleware import ExceptionHandlingMiddleware


class TestExceptionHandlingMiddleware:
    """Tests for the exception sanitization middleware."""

    @pytest.mark.asyncio
    async def test_normal_request_passes_through(self):
        """Normal requests should pass through without modification."""

        async def ok_handler(request):
            return JSONResponse({"status": "ok"})

        app_mock = AsyncMock(side_effect=ok_handler)
        middleware = ExceptionHandlingMiddleware(app_mock)

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/health",
            "headers": [],
        }
        request = Request(scope)
        response = await middleware.dispatch(request, app_mock)
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_unhandled_exception_returns_sanitized_500(self):
        """Unhandled exceptions should return sanitized 500 without leaking details."""

        async def broken_handler(request):
            raise RuntimeError("Sensitive: DB password=secret123")

        app_mock = AsyncMock(side_effect=broken_handler)
        middleware = ExceptionHandlingMiddleware(app_mock)

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/agents",
            "headers": [],
        }
        request = Request(scope)
        response = await middleware.dispatch(request, app_mock)

        assert response.status_code == 500
        import json
        body = json.loads(response.body)
        assert body["detail"] == "Internal server error"
        assert "password" not in body["detail"]
