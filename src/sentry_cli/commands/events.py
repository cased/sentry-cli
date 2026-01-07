"""Events commands."""

import json

import click

from sentry_cli.client import SentryClient, SentryClientError
from sentry_cli.formatters.text import format_event_detail, format_event_list


@click.group()
def events() -> None:
    """Manage Sentry events."""
    pass


@events.command("list")
@click.argument("issue_id")
@click.option(
    "--limit",
    "-l",
    type=int,
    default=25,
    help="Number of events to fetch (max 100)",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as JSON",
)
@click.pass_context
def list_events(
    ctx: click.Context,
    issue_id: str,
    limit: int,
    as_json: bool,
) -> None:
    """List events for a specific issue."""
    try:
        with SentryClient(org=ctx.obj.get("org"), base_url=ctx.obj.get("url")) as client:
            events_list = client.list_issue_events(issue_id, limit=limit)

            if as_json:
                click.echo(json.dumps([e.model_dump(mode="json") for e in events_list], indent=2))
            else:
                click.echo(format_event_list(events_list))

    except SentryClientError as e:
        raise click.ClickException(str(e)) from None


@events.command("get")
@click.argument("event_id")
@click.option(
    "--project",
    "-p",
    envvar="SENTRY_PROJECT",
    required=True,
    help="Project slug (required)",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as JSON",
)
@click.pass_context
def get_event(
    ctx: click.Context,
    event_id: str,
    project: str,
    as_json: bool,
) -> None:
    """Get detailed information about a specific event."""
    try:
        with SentryClient(org=ctx.obj.get("org"), base_url=ctx.obj.get("url")) as client:
            event = client.get_event(project, event_id)

            if as_json:
                click.echo(json.dumps(event.model_dump(mode="json"), indent=2))
            else:
                click.echo(format_event_detail(event))

    except SentryClientError as e:
        raise click.ClickException(str(e)) from None
