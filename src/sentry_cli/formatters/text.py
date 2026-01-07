"""Text formatters for human-readable CLI output."""

from rich.console import Console
from rich.table import Table

from sentry_cli.models import (
    SentryEvent,
    SentryIssue,
    SentryProject,
    StacktraceFrame,
)

console = Console()


def format_issue_list(issues: list[SentryIssue]) -> str:
    """Format a list of issues as a table."""
    if not issues:
        return "No issues found."

    table = Table(title="Issues", show_header=True, header_style="bold")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Title", style="white")
    table.add_column("Events", justify="right", style="yellow")
    table.add_column("Users", justify="right", style="magenta")
    table.add_column("Last Seen", style="dim")

    for issue in issues:
        last_seen = issue.last_seen.strftime("%Y-%m-%d %H:%M") if issue.last_seen else "Unknown"
        table.add_row(
            issue.short_id,
            _truncate(issue.title, 60),
            str(issue.count or "0"),
            str(issue.user_count),
            last_seen,
        )

    # Render to string
    with console.capture() as capture:
        console.print(table)
    return capture.get()


def format_issue_detail(issue: SentryIssue, events: list[SentryEvent]) -> str:
    """Format detailed issue information."""
    lines = []

    # Header
    lines.append(f"\n{'=' * 60}")
    lines.append(f"Issue: {issue.short_id}")
    lines.append(f"{'=' * 60}\n")

    # Basic info
    lines.append(f"Title:       {issue.title}")
    if issue.culprit:
        lines.append(f"Culprit:     {issue.culprit}")
    lines.append(f"Level:       {issue.level or 'error'}")
    lines.append(f"Status:      {issue.status or 'unresolved'}")
    lines.append(f"Platform:    {issue.platform or 'unknown'}")
    lines.append(f"Events:      {issue.count or 0}")
    lines.append(f"Users:       {issue.user_count}")

    if issue.first_seen:
        lines.append(f"First Seen:  {issue.first_seen.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    if issue.last_seen:
        lines.append(f"Last Seen:   {issue.last_seen.strftime('%Y-%m-%d %H:%M:%S UTC')}")

    if issue.permalink:
        lines.append(f"Link:        {issue.permalink}")

    # Events
    if events:
        lines.append(f"\n{'-' * 60}")
        lines.append(f"Recent Events ({len(events)})")
        lines.append(f"{'-' * 60}\n")

        for i, event in enumerate(events, 1):
            lines.append(f"Event {i}: {event.event_id}")
            if event.datetime:
                lines.append(f"  Time: {event.datetime.strftime('%Y-%m-%d %H:%M:%S UTC')}")

            # Exception
            exception = event.get_exception()
            if exception and exception.values:
                for exc in exception.values:
                    lines.append(f"\n  Exception: {exc.type or 'Exception'}")
                    if exc.value:
                        lines.append(f"  Message:   {exc.value}")

                    if exc.stacktrace and exc.stacktrace.frames:
                        lines.append("\n  Stacktrace (most recent call last):")
                        for frame in exc.stacktrace.frames:
                            lines.append(_format_frame(frame))

            lines.append("")

    return "\n".join(lines)


def format_event_list(events: list[SentryEvent]) -> str:
    """Format a list of events as a table."""
    if not events:
        return "No events found."

    table = Table(title="Events", show_header=True, header_style="bold")
    table.add_column("Event ID", style="cyan", no_wrap=True)
    table.add_column("Title", style="white")
    table.add_column("Time", style="dim")

    for event in events:
        event_time = event.datetime.strftime("%Y-%m-%d %H:%M") if event.datetime else "Unknown"
        table.add_row(
            event.event_id[:12] + "...",
            _truncate(event.title or event.message or "No title", 50),
            event_time,
        )

    with console.capture() as capture:
        console.print(table)
    return capture.get()


def format_event_detail(event: SentryEvent) -> str:
    """Format detailed event information."""
    lines = []

    lines.append(f"\n{'=' * 60}")
    lines.append(f"Event: {event.event_id}")
    lines.append(f"{'=' * 60}\n")

    if event.title:
        lines.append(f"Title:    {event.title}")
    if event.message:
        lines.append(f"Message:  {event.message}")
    if event.platform:
        lines.append(f"Platform: {event.platform}")
    if event.datetime:
        lines.append(f"Time:     {event.datetime.strftime('%Y-%m-%d %H:%M:%S UTC')}")

    # Tags
    if event.tags:
        lines.append(f"\n{'-' * 40}")
        lines.append("Tags:")
        for tag in event.tags:
            lines.append(f"  {tag.get('key', 'unknown')}: {tag.get('value', 'unknown')}")

    # User
    if event.user:
        lines.append(f"\n{'-' * 40}")
        lines.append("User:")
        if event.user.id:
            lines.append(f"  ID:    {event.user.id}")
        if event.user.email:
            lines.append(f"  Email: {event.user.email}")
        if event.user.ip_address:
            lines.append(f"  IP:    {event.user.ip_address}")

    # Exception
    exception = event.get_exception()
    if exception and exception.values:
        lines.append(f"\n{'-' * 40}")
        lines.append("Exception:")
        for exc in exception.values:
            lines.append(f"\n  Type:    {exc.type or 'Exception'}")
            if exc.value:
                lines.append(f"  Message: {exc.value}")

            if exc.stacktrace and exc.stacktrace.frames:
                lines.append("\n  Stacktrace (most recent call last):")
                for frame in exc.stacktrace.frames:
                    lines.append(_format_frame(frame))

    # Breadcrumbs
    breadcrumbs = event.get_breadcrumbs()
    if breadcrumbs and breadcrumbs.values:
        lines.append(f"\n{'-' * 40}")
        lines.append("Breadcrumbs:")
        for bc in breadcrumbs.values[-10:]:  # Last 10 breadcrumbs
            ts = bc.timestamp.strftime("%H:%M:%S") if bc.timestamp else "??:??:??"
            msg = bc.message or bc.data.get("message", "")
            category = bc.category or bc.type or "unknown"
            lines.append(f"  [{ts}] {category}: {msg}")

    # Request
    request = event.get_request()
    if request:
        lines.append(f"\n{'-' * 40}")
        lines.append("Request:")
        if request.method and request.url:
            lines.append(f"  {request.method} {request.url}")
        if request.query_string:
            lines.append(f"  Query: {request.query_string}")

    return "\n".join(lines)


def format_project_list(projects: list[SentryProject]) -> str:
    """Format a list of projects as a table."""
    if not projects:
        return "No projects found."

    table = Table(title="Projects", show_header=True, header_style="bold")
    table.add_column("Slug", style="cyan", no_wrap=True)
    table.add_column("Name", style="white")
    table.add_column("Platform", style="dim")

    for project in projects:
        table.add_row(
            project.slug,
            project.name,
            project.platform or "unknown",
        )

    with console.capture() as capture:
        console.print(table)
    return capture.get()


def _format_frame(frame: StacktraceFrame) -> str:
    """Format a single stacktrace frame."""
    filename = frame.filename or frame.abs_path or "<unknown>"
    lineno = frame.lineno or "?"
    function = frame.function or "<unknown>"

    line = f"    {filename}:{lineno} in {function}"

    if frame.in_app:
        line = f"  > {filename}:{lineno} in {function}"

    if frame.context_line:
        line += f"\n        {frame.context_line.strip()}"

    return line


def _truncate(text: str, length: int) -> str:
    """Truncate text to a maximum length."""
    if len(text) <= length:
        return text
    return text[: length - 3] + "..."
