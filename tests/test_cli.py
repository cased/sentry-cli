"""Tests for CLI commands."""

from typing import Any

import pytest
import respx
from click.testing import CliRunner
from httpx import Response

from sentry_cli.cli import cli


@pytest.fixture
def runner() -> CliRunner:
    """Create a CLI test runner."""
    return CliRunner()


class TestCLI:
    """Tests for main CLI."""

    def test_help(self, runner: CliRunner) -> None:
        """Test --help shows usage."""
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Sentry CLI" in result.output

    def test_version(self, runner: CliRunner) -> None:
        """Test --version shows version."""
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output


class TestIssuesCommands:
    """Tests for issues commands."""

    def test_issues_list(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
        sample_issue_data: dict[str, Any],
    ) -> None:
        """Test issues list command."""
        mock_sentry_api.get("/organizations/test-org/issues/").mock(
            return_value=Response(200, json=[sample_issue_data])
        )

        result = runner.invoke(cli, ["issues", "list"])

        assert result.exit_code == 0
        assert "TEST-1" in result.output

    def test_issues_list_json(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
        sample_issue_data: dict[str, Any],
    ) -> None:
        """Test issues list with JSON output."""
        mock_sentry_api.get("/organizations/test-org/issues/").mock(
            return_value=Response(200, json=[sample_issue_data])
        )

        result = runner.invoke(cli, ["issues", "list", "--json"])

        assert result.exit_code == 0
        assert '"id": "12345"' in result.output

    def test_issues_get(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
        sample_issue_data: dict[str, Any],
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test issues get command."""
        mock_sentry_api.get("/organizations/test-org/issues/12345/").mock(
            return_value=Response(200, json=sample_issue_data)
        )
        mock_sentry_api.get("/organizations/test-org/issues/12345/events/").mock(
            return_value=Response(200, json=[sample_event_data])
        )

        result = runner.invoke(cli, ["issues", "get", "12345"])

        assert result.exit_code == 0
        assert "TEST-1" in result.output
        assert "ValueError" in result.output


class TestEventsCommands:
    """Tests for events commands."""

    def test_events_list(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test events list command."""
        mock_sentry_api.get("/organizations/test-org/issues/12345/events/").mock(
            return_value=Response(200, json=[sample_event_data])
        )

        result = runner.invoke(cli, ["events", "list", "12345"])

        assert result.exit_code == 0
        assert "abc123" in result.output

    def test_events_get(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test events get command."""
        mock_sentry_api.get("/projects/test-org/test-project/events/abc123/").mock(
            return_value=Response(200, json=sample_event_data)
        )

        result = runner.invoke(cli, ["events", "get", "abc123", "--project", "test-project"])

        assert result.exit_code == 0
        assert "abc123def456" in result.output


class TestProjectsCommands:
    """Tests for projects commands."""

    def test_projects_list(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
        sample_project_data: dict[str, Any],
    ) -> None:
        """Test projects list command."""
        mock_sentry_api.get("/organizations/test-org/projects/").mock(
            return_value=Response(200, json=[sample_project_data])
        )

        result = runner.invoke(cli, ["projects", "list"])

        assert result.exit_code == 0
        assert "test-project" in result.output


class TestContextCommand:
    """Tests for context command."""

    def test_context(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
        sample_issue_data: dict[str, Any],
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test context command."""
        mock_sentry_api.get("/organizations/test-org/issues/12345/").mock(
            return_value=Response(200, json=sample_issue_data)
        )
        mock_sentry_api.get("/organizations/test-org/issues/12345/events/").mock(
            return_value=Response(200, json=[sample_event_data])
        )

        result = runner.invoke(cli, ["context", "12345"])

        assert result.exit_code == 0
        assert "## Sentry Issue:" in result.output
        assert "### Summary" in result.output
        assert "### Stacktrace" in result.output


class TestErrorHandling:
    """Tests for CLI error handling."""

    def test_auth_error(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
    ) -> None:
        """Test authentication error is handled."""
        mock_sentry_api.get("/organizations/test-org/projects/").mock(
            return_value=Response(401, json={"detail": "Invalid token"})
        )

        result = runner.invoke(cli, ["projects", "list"])

        assert result.exit_code != 0
        assert "Invalid authentication token" in result.output

    def test_not_found_error(
        self,
        runner: CliRunner,
        mock_sentry_api: respx.MockRouter,
    ) -> None:
        """Test not found error is handled."""
        mock_sentry_api.get("/organizations/test-org/issues/99999/").mock(
            return_value=Response(404, json={"detail": "Not found"})
        )

        result = runner.invoke(cli, ["issues", "get", "99999"])

        assert result.exit_code != 0
        assert "not found" in result.output.lower()
