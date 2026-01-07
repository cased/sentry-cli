"""Pytest fixtures for sentry-cli tests."""

from collections.abc import Generator
from typing import Any

import pytest
import respx

from sentry_cli.client import SentryClient


@pytest.fixture(autouse=True)
def set_env_vars(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set required environment variables for tests."""
    monkeypatch.setenv("SENTRY_AUTH_TOKEN", "test-token")
    monkeypatch.setenv("SENTRY_ORG", "test-org")
    monkeypatch.setenv("SENTRY_PROJECT", "test-project")


@pytest.fixture
def sentry_client() -> Generator[SentryClient, None, None]:
    """Create a Sentry client for testing."""
    client = SentryClient(
        auth_token="test-token",
        org="test-org",
        base_url="https://sentry.io",
    )
    yield client
    client.close()


@pytest.fixture
def mock_sentry_api() -> Generator[respx.MockRouter, None, None]:
    """Mock Sentry API responses."""
    with respx.mock(base_url="https://sentry.io/api/0") as respx_mock:
        yield respx_mock


@pytest.fixture
def sample_issue_data() -> dict[str, Any]:
    """Sample issue data from Sentry API."""
    return {
        "id": "12345",
        "shortId": "TEST-1",
        "title": "ValueError: Invalid input",
        "culprit": "app.views.process_data",
        "permalink": "https://sentry.io/organizations/test-org/issues/12345/",
        "level": "error",
        "status": "unresolved",
        "platform": "python",
        "project": {
            "id": "1",
            "slug": "test-project",
            "name": "Test Project",
            "platform": "python",
        },
        "type": "error",
        "metadata": {
            "type": "ValueError",
            "value": "Invalid input",
        },
        "count": "47",
        "userCount": 12,
        "firstSeen": "2024-01-15T10:30:00Z",
        "lastSeen": "2024-01-15T14:22:00Z",
    }


@pytest.fixture
def sample_event_data() -> dict[str, Any]:
    """Sample event data from Sentry API."""
    return {
        "eventID": "abc123def456",
        "id": "abc123def456",
        "groupID": "12345",
        "title": "ValueError: Invalid input",
        "message": "Invalid input",
        "platform": "python",
        "dateCreated": "2024-01-15T14:22:00Z",
        "tags": [
            {"key": "environment", "value": "production"},
            {"key": "release", "value": "v1.2.3"},
            {"key": "server_name", "value": "web-01"},
        ],
        "entries": [
            {
                "type": "exception",
                "data": {
                    "values": [
                        {
                            "type": "ValueError",
                            "value": "Invalid input: expected integer, got string",
                            "module": "builtins",
                            "stacktrace": {
                                "frames": [
                                    {
                                        "filename": "app/utils.py",
                                        "absPath": "/app/utils.py",
                                        "function": "validate",
                                        "module": "app.utils",
                                        "lineno": 42,
                                        "colNo": 8,
                                        "contextLine": "    raise ValueError(f'Invalid input: {msg}')",
                                        "preContext": [
                                            "def validate(data):",
                                            "    if not isinstance(data, int):",
                                            "        msg = 'expected integer, got string'",
                                        ],
                                        "postContext": [
                                            "    return data",
                                            "",
                                        ],
                                        "inApp": True,
                                    },
                                    {
                                        "filename": "app/views.py",
                                        "absPath": "/app/views.py",
                                        "function": "process_data",
                                        "module": "app.views",
                                        "lineno": 15,
                                        "contextLine": "    result = validate(user_input)",
                                        "inApp": True,
                                    },
                                ],
                            },
                        }
                    ]
                },
            },
            {
                "type": "breadcrumbs",
                "data": {
                    "values": [
                        {
                            "type": "http",
                            "category": "http",
                            "message": "GET /api/data",
                            "level": "info",
                            "timestamp": "2024-01-15T14:21:58Z",
                            "data": {"url": "/api/data", "method": "GET"},
                        },
                        {
                            "type": "default",
                            "category": "log",
                            "message": "Processing user input",
                            "level": "info",
                            "timestamp": "2024-01-15T14:21:59Z",
                            "data": {},
                        },
                    ]
                },
            },
            {
                "type": "request",
                "data": {
                    "url": "https://example.com/api/process",
                    "method": "POST",
                    "headers": [
                        ["Content-Type", "application/json"],
                        ["User-Agent", "Mozilla/5.0"],
                    ],
                    "queryString": "debug=true",
                    "data": {"input": "test"},
                },
            },
        ],
        "user": {
            "id": "user-123",
            "email": "test@example.com",
            "username": "testuser",
            "ipAddress": "192.168.1.1",
        },
        "sdk": {
            "name": "sentry.python",
            "version": "1.14.0",
        },
        "release": {"version": "v1.2.3"},
    }


@pytest.fixture
def sample_project_data() -> dict[str, Any]:
    """Sample project data from Sentry API."""
    return {
        "id": "1",
        "slug": "test-project",
        "name": "Test Project",
        "platform": "python",
    }
