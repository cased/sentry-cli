"""Tests for the Sentry API client."""

from typing import Any

import pytest
import respx
from httpx import Response

from sentry_cli.client import (
    SentryAuthError,
    SentryClient,
    SentryClientError,
    SentryNotFoundError,
)


class TestSentryClientInit:
    """Tests for SentryClient initialization."""

    def test_init_with_params(self) -> None:
        """Test client initialization with explicit parameters."""
        client = SentryClient(
            auth_token="my-token",
            org="my-org",
            base_url="https://custom.sentry.io",
        )
        assert client.auth_token == "my-token"
        assert client.org == "my-org"
        assert client.base_url == "https://custom.sentry.io"
        client.close()

    def test_init_from_env(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test client initialization from environment variables."""
        monkeypatch.setenv("SENTRY_AUTH_TOKEN", "env-token")
        monkeypatch.setenv("SENTRY_ORG", "env-org")
        monkeypatch.setenv("SENTRY_URL", "https://env.sentry.io")

        client = SentryClient()
        assert client.auth_token == "env-token"
        assert client.org == "env-org"
        assert client.base_url == "https://env.sentry.io"
        client.close()

    def test_init_missing_token(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that missing auth token raises error."""
        monkeypatch.delenv("SENTRY_AUTH_TOKEN", raising=False)

        with pytest.raises(SentryClientError, match="No auth token provided"):
            SentryClient(org="test-org")

    def test_init_missing_org(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that missing org raises error."""
        monkeypatch.delenv("SENTRY_ORG", raising=False)

        with pytest.raises(SentryClientError, match="No organization provided"):
            SentryClient(auth_token="test-token")

    def test_default_base_url(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that default base URL is sentry.io."""
        monkeypatch.delenv("SENTRY_URL", raising=False)

        client = SentryClient(auth_token="test", org="test")
        assert client.base_url == "https://sentry.io"
        client.close()


class TestSentryClientAPI:
    """Tests for SentryClient API methods."""

    def test_list_projects(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
        sample_project_data: dict[str, Any],
    ) -> None:
        """Test listing projects."""
        mock_sentry_api.get("/organizations/test-org/projects/").mock(
            return_value=Response(200, json=[sample_project_data])
        )

        projects = sentry_client.list_projects()

        assert len(projects) == 1
        assert projects[0].slug == "test-project"
        assert projects[0].name == "Test Project"

    def test_list_issues(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
        sample_issue_data: dict[str, Any],
    ) -> None:
        """Test listing issues."""
        mock_sentry_api.get("/organizations/test-org/issues/").mock(
            return_value=Response(200, json=[sample_issue_data])
        )

        issues = sentry_client.list_issues(project="test-project")

        assert len(issues) == 1
        assert issues[0].id == "12345"
        assert issues[0].short_id == "TEST-1"
        assert issues[0].title == "ValueError: Invalid input"

    def test_get_issue(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
        sample_issue_data: dict[str, Any],
    ) -> None:
        """Test getting a specific issue."""
        mock_sentry_api.get("/organizations/test-org/issues/12345/").mock(
            return_value=Response(200, json=sample_issue_data)
        )

        issue = sentry_client.get_issue("12345")

        assert issue.id == "12345"
        assert issue.title == "ValueError: Invalid input"
        assert issue.user_count == 12

    def test_list_issue_events(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test listing events for an issue."""
        mock_sentry_api.get("/organizations/test-org/issues/12345/events/").mock(
            return_value=Response(200, json=[sample_event_data])
        )

        events = sentry_client.list_issue_events("12345")

        assert len(events) == 1
        assert events[0].event_id == "abc123def456"

    def test_get_event(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test getting a specific event."""
        mock_sentry_api.get("/projects/test-org/test-project/events/abc123/").mock(
            return_value=Response(200, json=sample_event_data)
        )

        event = sentry_client.get_event("test-project", "abc123")

        assert event.event_id == "abc123def456"
        assert event.platform == "python"

    def test_get_latest_event(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test getting the latest event for an issue."""
        mock_sentry_api.get("/organizations/test-org/issues/12345/events/latest/").mock(
            return_value=Response(200, json=sample_event_data)
        )

        event = sentry_client.get_latest_event("12345")

        assert event.event_id == "abc123def456"


class TestSentryClientErrors:
    """Tests for SentryClient error handling."""

    def test_auth_error_401(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
    ) -> None:
        """Test 401 raises auth error."""
        mock_sentry_api.get("/organizations/test-org/projects/").mock(
            return_value=Response(401, json={"detail": "Invalid token"})
        )

        with pytest.raises(SentryAuthError, match="Invalid authentication token"):
            sentry_client.list_projects()

    def test_auth_error_403(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
    ) -> None:
        """Test 403 raises auth error."""
        mock_sentry_api.get("/organizations/test-org/projects/").mock(
            return_value=Response(403, json={"detail": "Forbidden"})
        )

        with pytest.raises(SentryAuthError, match="Access forbidden"):
            sentry_client.list_projects()

    def test_not_found_error(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
    ) -> None:
        """Test 404 raises not found error."""
        mock_sentry_api.get("/organizations/test-org/issues/99999/").mock(
            return_value=Response(404, json={"detail": "Not found"})
        )

        with pytest.raises(SentryNotFoundError, match="Resource not found"):
            sentry_client.get_issue("99999")

    def test_generic_api_error(
        self,
        sentry_client: SentryClient,
        mock_sentry_api: respx.MockRouter,
    ) -> None:
        """Test other errors raise generic client error."""
        mock_sentry_api.get("/organizations/test-org/projects/").mock(
            return_value=Response(500, json={"detail": "Internal error"})
        )

        with pytest.raises(SentryClientError, match="API error 500"):
            sentry_client.list_projects()


class TestSentryClientContextManager:
    """Tests for context manager support."""

    def test_context_manager(self, mock_sentry_api: respx.MockRouter) -> None:
        """Test client works as context manager."""
        mock_sentry_api.get("/organizations/test-org/projects/").mock(
            return_value=Response(200, json=[])
        )

        with SentryClient(auth_token="test", org="test-org") as client:
            projects = client.list_projects()
            assert projects == []
