"""Data models for Sentry API responses."""

from datetime import datetime as dt
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SentryUser(BaseModel):
    """User affected by an issue."""

    id: str | None = None
    email: str | None = None
    username: str | None = None
    ip_address: str | None = Field(None, alias="ipAddress")


class SentryProject(BaseModel):
    """Sentry project."""

    id: str
    slug: str
    name: str
    platform: str | None = None


class SentryRelease(BaseModel):
    """Sentry release information."""

    version: str | None = None


class SentryStats(BaseModel):
    """Issue statistics."""

    events_24h: int = Field(0, alias="24h")


class SentryIssue(BaseModel):
    """Sentry issue (group of similar events)."""

    id: str
    short_id: str = Field(alias="shortId")
    title: str
    culprit: str | None = None
    permalink: str | None = None
    level: str | None = None
    status: str | None = None
    platform: str | None = None
    project: SentryProject | None = None
    type: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    count: str | None = None
    user_count: int = Field(0, alias="userCount")
    first_seen: dt | None = Field(None, alias="firstSeen")
    last_seen: dt | None = Field(None, alias="lastSeen")

    model_config = ConfigDict(populate_by_name=True)


class StacktraceFrame(BaseModel):
    """A single frame in a stacktrace."""

    filename: str | None = None
    abs_path: str | None = Field(None, alias="absPath")
    function: str | None = None
    module: str | None = None
    lineno: int | None = None
    colno: int | None = Field(None, alias="colNo")
    context_line: str | None = Field(None, alias="contextLine")
    pre_context: list[str] = Field(default_factory=list, alias="preContext")
    post_context: list[str] = Field(default_factory=list, alias="postContext")
    in_app: bool = Field(False, alias="inApp")
    vars: dict[str, Any] | None = None

    model_config = ConfigDict(populate_by_name=True)


class Stacktrace(BaseModel):
    """Stacktrace containing frames."""

    frames: list[StacktraceFrame] = Field(default_factory=list)


class ExceptionValue(BaseModel):
    """Exception details."""

    type: str | None = None
    value: str | None = None
    module: str | None = None
    stacktrace: Stacktrace | None = None
    mechanism: dict[str, Any] | None = None

    model_config = ConfigDict(populate_by_name=True)


class ExceptionEntry(BaseModel):
    """Exception entry containing values."""

    values: list[ExceptionValue] = Field(default_factory=list)


class Breadcrumb(BaseModel):
    """Breadcrumb - action/event before the error."""

    type: str | None = None
    category: str | None = None
    message: str | None = None
    level: str | None = None
    timestamp: dt | None = None
    data: dict[str, Any] | None = None


class BreadcrumbsEntry(BaseModel):
    """Breadcrumbs entry containing values."""

    values: list[Breadcrumb] = Field(default_factory=list)


class RequestEntry(BaseModel):
    """HTTP request context."""

    url: str | None = None
    method: str | None = None
    headers: list[list[str]] = Field(default_factory=list)
    query_string: str | None = Field(None, alias="queryString")
    data: dict[str, Any] | str | None = None
    env: dict[str, Any] | None = None


class EventEntry(BaseModel):
    """An entry in a Sentry event (exception, breadcrumbs, request, etc.)."""

    type: str
    data: dict[str, Any] = Field(default_factory=dict)


class SentryEvent(BaseModel):
    """A single error event."""

    event_id: str = Field(alias="eventID")
    id: str | None = None
    group_id: str | None = Field(None, alias="groupID")
    title: str | None = None
    message: str | None = None
    platform: str | None = None
    datetime: dt | None = Field(None, alias="dateCreated")
    tags: list[dict[str, str]] = Field(default_factory=list)
    entries: list[EventEntry] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)
    contexts: dict[str, Any] = Field(default_factory=dict)
    user: SentryUser | None = None
    sdk: dict[str, Any] | None = None
    release: SentryRelease | str | None = None

    model_config = ConfigDict(populate_by_name=True)

    def get_exception(self) -> ExceptionEntry | None:
        """Extract exception entry from event."""
        for entry in self.entries:
            if entry.type == "exception":
                return ExceptionEntry(**entry.data)
        return None

    def get_breadcrumbs(self) -> BreadcrumbsEntry | None:
        """Extract breadcrumbs entry from event."""
        for entry in self.entries:
            if entry.type == "breadcrumbs":
                return BreadcrumbsEntry(**entry.data)
        return None

    def get_request(self) -> RequestEntry | None:
        """Extract request entry from event."""
        for entry in self.entries:
            if entry.type == "request":
                return RequestEntry(**entry.data)
        return None


class IssueWithEvents(BaseModel):
    """Issue with its associated events."""

    issue: SentryIssue
    events: list[SentryEvent] = Field(default_factory=list)
