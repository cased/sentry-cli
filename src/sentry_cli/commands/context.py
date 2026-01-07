"""Context generation command for AI-assisted debugging."""

import click

from sentry_cli.client import SentryClient, SentryClientError
from sentry_cli.formatters.markdown import format_issue_context


@click.command()
@click.argument("issue_id")
@click.option(
    "--events",
    "-e",
    type=int,
    default=3,
    help="Number of events to analyze",
)
@click.option(
    "--with-source",
    is_flag=True,
    help="Include source code snippets if available",
)
@click.pass_context
def context(
    ctx: click.Context,
    issue_id: str,
    events: int,
    with_source: bool,
) -> None:
    """Generate comprehensive context for Claude Code.

    This is the primary command for AI-assisted debugging. It outputs
    a markdown document with all relevant information about an issue.
    """
    try:
        with SentryClient(org=ctx.obj.get("org"), base_url=ctx.obj.get("url")) as client:
            issue = client.get_issue(issue_id)

            # Fetch full event details (list endpoint doesn't include stacktraces)
            events_list = []

            # Get the latest event with full details first
            try:
                latest_event = client.get_latest_event(issue_id)
                events_list.append(latest_event)
            except Exception:
                pass  # Issue may have no events

            # If more events requested, fetch them individually
            if events > 1 and issue.project:
                event_summaries = client.list_issue_events(issue_id, limit=events)
                for event_summary in event_summaries[: events - 1]:
                    # Skip if we already have this event
                    if events_list and event_summary.event_id == events_list[0].event_id:
                        continue
                    try:
                        full_event = client.get_event(issue.project.slug, event_summary.event_id)
                        events_list.append(full_event)
                    except Exception:
                        pass  # Skip events we can't fetch

            output = format_issue_context(issue, events_list, with_source=with_source)
            click.echo(output)

    except SentryClientError as e:
        raise click.ClickException(str(e)) from None
