"""Tests for output formatters."""

from typing import Any

from sentry_cli.formatters.markdown import format_issue_context
from sentry_cli.formatters.text import (
    format_event_detail,
    format_event_list,
    format_issue_detail,
    format_issue_list,
    format_project_list,
)
from sentry_cli.models import SentryEvent, SentryIssue, SentryProject


class TestTextFormatters:
    """Tests for text formatters."""

    def test_format_issue_list_empty(self) -> None:
        """Test formatting empty issue list."""
        result = format_issue_list([])
        assert result == "No issues found."

    def test_format_issue_list(self, sample_issue_data: dict[str, Any]) -> None:
        """Test formatting issue list."""
        issues = [SentryIssue(**sample_issue_data)]
        result = format_issue_list(issues)

        assert "TEST-1" in result
        assert "ValueError: Invalid input" in result
        assert "47" in result  # event count
        assert "12" in result  # user count

    def test_format_issue_detail(
        self,
        sample_issue_data: dict[str, Any],
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test formatting issue detail."""
        issue = SentryIssue(**sample_issue_data)
        events = [SentryEvent(**sample_event_data)]
        result = format_issue_detail(issue, events)

        assert "TEST-1" in result
        assert "ValueError: Invalid input" in result
        assert "app.views.process_data" in result  # culprit
        assert "ValueError" in result  # exception type
        assert "Stacktrace" in result

    def test_format_event_list_empty(self) -> None:
        """Test formatting empty event list."""
        result = format_event_list([])
        assert result == "No events found."

    def test_format_event_list(self, sample_event_data: dict[str, Any]) -> None:
        """Test formatting event list."""
        events = [SentryEvent(**sample_event_data)]
        result = format_event_list(events)

        assert "abc123def456" in result or "abc123" in result
        assert "ValueError" in result

    def test_format_event_detail(self, sample_event_data: dict[str, Any]) -> None:
        """Test formatting event detail."""
        event = SentryEvent(**sample_event_data)
        result = format_event_detail(event)

        assert "abc123def456" in result
        assert "ValueError" in result
        assert "Invalid input" in result
        assert "Breadcrumbs" in result
        assert "Request" in result

    def test_format_project_list_empty(self) -> None:
        """Test formatting empty project list."""
        result = format_project_list([])
        assert result == "No projects found."

    def test_format_project_list(self, sample_project_data: dict[str, Any]) -> None:
        """Test formatting project list."""
        projects = [SentryProject(**sample_project_data)]
        result = format_project_list(projects)

        assert "test-project" in result
        assert "Test Project" in result
        assert "python" in result


class TestMarkdownFormatters:
    """Tests for markdown formatters."""

    def test_format_issue_context(
        self,
        sample_issue_data: dict[str, Any],
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test formatting issue context for AI."""
        issue = SentryIssue(**sample_issue_data)
        events = [SentryEvent(**sample_event_data)]
        result = format_issue_context(issue, events)

        # Check structure
        assert "## Sentry Issue:" in result
        assert "### Summary" in result
        assert "### Environment" in result
        assert "### Exception" in result
        assert "### Stacktrace" in result
        assert "### Breadcrumbs" in result
        assert "### Request Context" in result
        assert "### Tags" in result

        # Check content
        assert "TEST-1" in result
        assert "ValueError" in result
        assert "Invalid input" in result
        assert "production" in result  # environment tag
        assert "v1.2.3" in result  # release

    def test_format_issue_context_highlights_in_app_frames(
        self,
        sample_issue_data: dict[str, Any],
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test that in-app frames are highlighted."""
        issue = SentryIssue(**sample_issue_data)
        events = [SentryEvent(**sample_event_data)]
        result = format_issue_context(issue, events)

        assert "Key Application Frames" in result
        assert "app/utils.py" in result
        assert "app/views.py" in result

    def test_format_issue_context_redacts_sensitive_data(
        self,
        sample_issue_data: dict[str, Any],
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test that sensitive data is redacted."""
        issue = SentryIssue(**sample_issue_data)
        events = [SentryEvent(**sample_event_data)]
        result = format_issue_context(issue, events)

        # Email should be partially redacted
        assert "test@example.com" not in result
        # But user context should still be present
        assert "User Context" in result

    def test_format_issue_context_no_events(
        self,
        sample_issue_data: dict[str, Any],
    ) -> None:
        """Test formatting context with no events."""
        issue = SentryIssue(**sample_issue_data)
        result = format_issue_context(issue, [])

        assert "## Sentry Issue:" in result
        assert "### Summary" in result
        # Should not have event-specific sections
        assert "### Exception" not in result

    def test_format_issue_context_with_source(
        self,
        sample_issue_data: dict[str, Any],
        sample_event_data: dict[str, Any],
    ) -> None:
        """Test formatting context with source code."""
        issue = SentryIssue(**sample_issue_data)
        events = [SentryEvent(**sample_event_data)]
        result = format_issue_context(issue, events, with_source=True)

        # Should include context lines in stacktrace
        assert "raise ValueError" in result
