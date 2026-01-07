"""Markdown formatters optimized for AI consumption."""

import json

from sentry_cli.models import (
    SentryEvent,
    SentryIssue,
    StacktraceFrame,
)


def format_issue_context(
    issue: SentryIssue,
    events: list[SentryEvent],
    with_source: bool = False,
) -> str:
    """Format an issue with events as markdown for AI analysis.

    This is the primary format for Claude Code to understand and help fix errors.
    """
    lines = []

    # Header
    lines.append(f"## Sentry Issue: {issue.title}")
    lines.append("")

    # Summary
    lines.append("### Summary")
    lines.append("")
    lines.append(f"- **Issue ID**: {issue.short_id}")
    lines.append(f"- **Status**: {issue.status or 'unresolved'}")
    lines.append(f"- **Level**: {issue.level or 'error'}")
    if issue.first_seen:
        lines.append(f"- **First Seen**: {issue.first_seen.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    if issue.last_seen:
        lines.append(f"- **Last Seen**: {issue.last_seen.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    lines.append(f"- **Total Events**: {issue.count or 0}")
    lines.append(f"- **Users Affected**: {issue.user_count}")
    if issue.permalink:
        lines.append(f"- **Sentry Link**: {issue.permalink}")
    lines.append("")

    # Environment info from first event
    if events:
        event = events[0]
        lines.append("### Environment")
        lines.append("")

        # Extract environment from tags
        env_tags = ["environment", "release", "server_name", "browser", "os"]
        for tag in event.tags:
            key = tag.get("key", "")
            if key in env_tags:
                lines.append(
                    f"- **{key.replace('_', ' ').title()}**: {tag.get('value', 'unknown')}"
                )

        lines.append(f"- **Platform**: {event.platform or issue.platform or 'unknown'}")

        # SDK info
        if event.sdk:
            sdk_name = event.sdk.get("name", "unknown")
            sdk_version = event.sdk.get("version", "unknown")
            lines.append(f"- **SDK**: {sdk_name} {sdk_version}")

        lines.append("")

    # Exception details
    if events:
        lines.append("### Exception")
        lines.append("")

        for i, event in enumerate(events):
            exception = event.get_exception()
            if exception and exception.values:
                if len(events) > 1:
                    event_time = (
                        event.datetime.strftime("%Y-%m-%d %H:%M:%S")
                        if event.datetime
                        else "unknown time"
                    )
                    lines.append(f"#### Event {i + 1} ({event_time})")
                    lines.append("")

                for exc in exception.values:
                    exc_type = exc.type or "Exception"
                    exc_value = exc.value or "No message"
                    lines.append(f"**{exc_type}**: {exc_value}")
                    lines.append("")

                    if exc.mechanism:
                        mechanism_type = exc.mechanism.get("type", "")
                        if mechanism_type:
                            lines.append(f"*Mechanism*: {mechanism_type}")
                            lines.append("")
                break  # Only show first event's exception in detail

    # Stacktrace
    if events:
        event = events[0]
        exception = event.get_exception()
        if exception and exception.values:
            lines.append("### Stacktrace")
            lines.append("")
            lines.append("*Most recent call last:*")
            lines.append("")
            lines.append("```")

            for exc in exception.values:
                if exc.stacktrace and exc.stacktrace.frames:
                    # Show frames in reverse order (most recent last)
                    for frame in exc.stacktrace.frames:
                        lines.append(_format_frame_markdown(frame, with_source))

            lines.append("```")
            lines.append("")

            # Highlight in-app frames
            in_app_frames = []
            for exc in exception.values:
                if exc.stacktrace:
                    in_app_frames.extend([f for f in exc.stacktrace.frames if f.in_app])

            if in_app_frames:
                lines.append("#### Key Application Frames")
                lines.append("")
                lines.append(
                    "These frames are from your application code (most likely where the bug is):"
                )
                lines.append("")
                for frame in in_app_frames:
                    filename = frame.filename or frame.abs_path or "<unknown>"
                    lineno = frame.lineno or "?"
                    function = frame.function or "<unknown>"
                    lines.append(f"- `{filename}:{lineno}` in `{function}()`")
                    if frame.context_line:
                        lines.append("  ```")
                        if frame.pre_context:
                            for ctx_line in frame.pre_context[-2:]:
                                lines.append(f"  {ctx_line}")
                        lines.append(f"  {frame.context_line}  # <-- Error line")
                        if frame.post_context:
                            for ctx_line in frame.post_context[:2]:
                                lines.append(f"  {ctx_line}")
                        lines.append("  ```")
                lines.append("")

    # Breadcrumbs
    if events:
        event = events[0]
        breadcrumbs = event.get_breadcrumbs()
        if breadcrumbs and breadcrumbs.values:
            lines.append("### Breadcrumbs")
            lines.append("")
            lines.append("*Actions/events leading up to the error (most recent last):*")
            lines.append("")

            # Show last 15 breadcrumbs
            for bc in breadcrumbs.values[-15:]:
                ts = bc.timestamp.strftime("%H:%M:%S") if bc.timestamp else "??:??:??"
                category = bc.category or bc.type or "unknown"
                msg = bc.message or ""

                # Format data if no message
                if not msg and bc.data:
                    data_items = []
                    for k, v in list(bc.data.items())[:3]:
                        data_items.append(f"{k}={v}")
                    msg = ", ".join(data_items)

                level_indicator = ""
                if bc.level == "error":
                    level_indicator = " [ERROR]"
                elif bc.level == "warning":
                    level_indicator = " [WARN]"

                lines.append(f"- `{ts}` **{category}**{level_indicator}: {msg}")

            lines.append("")

    # Request context
    if events:
        event = events[0]
        request = event.get_request()
        if request:
            lines.append("### Request Context")
            lines.append("")

            if request.method and request.url:
                lines.append(f"- **Method**: {request.method}")
                lines.append(f"- **URL**: {request.url}")

            if request.query_string:
                lines.append(f"- **Query String**: `{request.query_string}`")

            if request.headers:
                lines.append("")
                lines.append("**Headers:**")
                lines.append("```")
                for header in request.headers[:10]:  # Limit headers
                    # Skip sensitive headers
                    if (
                        len(header) >= 2
                        and header[0].lower() not in ["authorization", "cookie", "x-api-key"]
                    ):
                        lines.append(f"{header[0]}: {header[1]}")
                lines.append("```")

            if request.data and isinstance(request.data, dict):
                lines.append("")
                lines.append("**Request Data:**")
                lines.append("```json")
                # Redact sensitive fields
                safe_data = {
                    k: "***" if "password" in k.lower() or "secret" in k.lower() else v
                    for k, v in request.data.items()
                }
                lines.append(json.dumps(safe_data, indent=2))
                lines.append("```")

            lines.append("")

    # Tags
    if events:
        event = events[0]
        if event.tags:
            lines.append("### Tags")
            lines.append("")
            for tag in event.tags:
                key = tag.get("key", "unknown")
                value = tag.get("value", "unknown")
                lines.append(f"- **{key}**: {value}")
            lines.append("")

    # User context
    if events:
        event = events[0]
        if event.user:
            lines.append("### User Context")
            lines.append("")
            if event.user.id:
                lines.append(f"- **User ID**: {event.user.id}")
            if event.user.email:
                # Partially redact email
                email = event.user.email
                at_idx = email.find("@")
                if at_idx > 2:
                    redacted = email[:2] + "***" + email[at_idx:]
                else:
                    redacted = "***" + email[at_idx:] if at_idx > 0 else email
                lines.append(f"- **Email**: {redacted}")
            if event.user.username:
                lines.append(f"- **Username**: {event.user.username}")
            if event.user.ip_address:
                lines.append(f"- **IP Address**: {event.user.ip_address}")
            lines.append("")

    # Footer with guidance
    lines.append("---")
    lines.append("")
    lines.append("*This context was generated by sentry-cli for AI-assisted debugging.*")

    return "\n".join(lines)


def _format_frame_markdown(frame: StacktraceFrame, with_source: bool = False) -> str:
    """Format a single stacktrace frame for markdown."""
    filename = frame.filename or frame.abs_path or "<unknown>"
    lineno = frame.lineno or "?"
    function = frame.function or "<unknown>"

    # Mark in-app frames
    marker = ">" if frame.in_app else " "

    line = f"{marker} {filename}:{lineno} in {function}()"

    if with_source and frame.context_line:
        line += f"\n    {frame.context_line.strip()}"

    return line
