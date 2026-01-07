"""Tests for data models."""

from typing import Any

from sentry_cli.models import (
    Breadcrumb,
    ExceptionValue,
    SentryEvent,
    SentryIssue,
    SentryProject,
    StacktraceFrame,
)


class TestSentryProject:
    """Tests for SentryProject model."""

    def test_parse_project(self, sample_project_data: dict[str, Any]) -> None:
        """Test parsing project data."""
        project = SentryProject(**sample_project_data)

        assert project.id == "1"
        assert project.slug == "test-project"
        assert project.name == "Test Project"
        assert project.platform == "python"


class TestSentryIssue:
    """Tests for SentryIssue model."""

    def test_parse_issue(self, sample_issue_data: dict[str, Any]) -> None:
        """Test parsing issue data."""
        issue = SentryIssue(**sample_issue_data)

        assert issue.id == "12345"
        assert issue.short_id == "TEST-1"
        assert issue.title == "ValueError: Invalid input"
        assert issue.culprit == "app.views.process_data"
        assert issue.level == "error"
        assert issue.status == "unresolved"
        assert issue.platform == "python"
        assert issue.count == "47"
        assert issue.user_count == 12
        assert issue.project is not None
        assert issue.project.slug == "test-project"

    def test_parse_issue_minimal(self) -> None:
        """Test parsing issue with minimal data."""
        data = {
            "id": "1",
            "shortId": "TEST-1",
            "title": "Error",
        }
        issue = SentryIssue(**data)

        assert issue.id == "1"
        assert issue.short_id == "TEST-1"
        assert issue.title == "Error"
        assert issue.culprit is None
        assert issue.user_count == 0


class TestSentryEvent:
    """Tests for SentryEvent model."""

    def test_parse_event(self, sample_event_data: dict[str, Any]) -> None:
        """Test parsing event data."""
        event = SentryEvent(**sample_event_data)

        assert event.event_id == "abc123def456"
        assert event.group_id == "12345"
        assert event.title == "ValueError: Invalid input"
        assert event.platform == "python"
        assert len(event.tags) == 3
        assert len(event.entries) == 3

    def test_get_exception(self, sample_event_data: dict[str, Any]) -> None:
        """Test extracting exception from event."""
        event = SentryEvent(**sample_event_data)
        exception = event.get_exception()

        assert exception is not None
        assert len(exception.values) == 1
        assert exception.values[0].type == "ValueError"
        assert "Invalid input" in (exception.values[0].value or "")

    def test_get_breadcrumbs(self, sample_event_data: dict[str, Any]) -> None:
        """Test extracting breadcrumbs from event."""
        event = SentryEvent(**sample_event_data)
        breadcrumbs = event.get_breadcrumbs()

        assert breadcrumbs is not None
        assert len(breadcrumbs.values) == 2
        assert breadcrumbs.values[0].category == "http"

    def test_get_request(self, sample_event_data: dict[str, Any]) -> None:
        """Test extracting request from event."""
        event = SentryEvent(**sample_event_data)
        request = event.get_request()

        assert request is not None
        assert request.url == "https://example.com/api/process"
        assert request.method == "POST"

    def test_get_exception_none(self) -> None:
        """Test get_exception returns None when no exception."""
        event = SentryEvent(eventID="test", entries=[])
        assert event.get_exception() is None


class TestStacktraceFrame:
    """Tests for StacktraceFrame model."""

    def test_parse_frame(self) -> None:
        """Test parsing stacktrace frame."""
        data = {
            "filename": "app/views.py",
            "absPath": "/app/views.py",
            "function": "process",
            "lineno": 42,
            "colNo": 8,
            "contextLine": "    result = do_something()",
            "preContext": ["def process():", "    data = get_data()"],
            "postContext": ["    return result"],
            "inApp": True,
        }
        frame = StacktraceFrame(**data)

        assert frame.filename == "app/views.py"
        assert frame.abs_path == "/app/views.py"
        assert frame.function == "process"
        assert frame.lineno == 42
        assert frame.colno == 8
        assert frame.context_line == "    result = do_something()"
        assert len(frame.pre_context) == 2
        assert len(frame.post_context) == 1
        assert frame.in_app is True


class TestExceptionValue:
    """Tests for ExceptionValue model."""

    def test_parse_exception(self) -> None:
        """Test parsing exception value."""
        data = {
            "type": "ValueError",
            "value": "Invalid input",
            "module": "builtins",
            "stacktrace": {
                "frames": [
                    {
                        "filename": "test.py",
                        "lineno": 10,
                        "function": "test",
                        "inApp": True,
                    }
                ]
            },
        }
        exc = ExceptionValue(**data)

        assert exc.type == "ValueError"
        assert exc.value == "Invalid input"
        assert exc.stacktrace is not None
        assert len(exc.stacktrace.frames) == 1


class TestBreadcrumb:
    """Tests for Breadcrumb model."""

    def test_parse_breadcrumb(self) -> None:
        """Test parsing breadcrumb."""
        data = {
            "type": "http",
            "category": "http",
            "message": "GET /api/data",
            "level": "info",
            "timestamp": "2024-01-15T14:21:58Z",
            "data": {"url": "/api/data"},
        }
        bc = Breadcrumb(**data)

        assert bc.type == "http"
        assert bc.category == "http"
        assert bc.message == "GET /api/data"
        assert bc.level == "info"
        assert bc.data["url"] == "/api/data"
