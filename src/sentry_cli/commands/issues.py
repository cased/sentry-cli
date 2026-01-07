"""Issues commands."""

import json

import click

from sentry_cli.client import SentryClient, SentryClientError
from sentry_cli.formatters.text import format_issue_detail, format_issue_list


@click.group()
def issues() -> None:
    """Manage Sentry issues."""
    pass


@issues.command("list")
@click.option(
    "--project",
    "-p",
    envvar="SENTRY_PROJECT",
    help="Project slug (env: SENTRY_PROJECT)",
)
@click.option(
    "--status",
    "-s",
    type=click.Choice(["unresolved", "resolved", "ignored"]),
    default="unresolved",
    help="Filter by status",
)
@click.option(
    "--limit",
    "-l",
    type=int,
    default=25,
    help="Number of issues to fetch (max 100)",
)
@click.option(
    "--query",
    "-q",
    help="Search query (Sentry search syntax)",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as JSON",
)
@click.pass_context
def list_issues(
    ctx: click.Context,
    project: str | None,
    status: str,
    limit: int,
    query: str | None,
    as_json: bool,
) -> None:
    """List issues from a Sentry project."""
    try:
        with SentryClient(org=ctx.obj.get("org"), base_url=ctx.obj.get("url")) as client:
            issues_list = client.list_issues(
                project=project,
                status=status,
                query=query,
                limit=limit,
            )

            if as_json:
                click.echo(json.dumps([i.model_dump(mode="json") for i in issues_list], indent=2))
            else:
                click.echo(format_issue_list(issues_list))

    except SentryClientError as e:
        raise click.ClickException(str(e)) from None


@issues.command("get")
@click.argument("issue_id")
@click.option(
    "--events",
    "-e",
    type=int,
    default=1,
    help="Number of recent events to include",
)
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as JSON",
)
@click.pass_context
def get_issue(
    ctx: click.Context,
    issue_id: str,
    events: int,
    as_json: bool,
) -> None:
    """Get detailed information about a specific issue."""
    try:
        with SentryClient(org=ctx.obj.get("org"), base_url=ctx.obj.get("url")) as client:
            issue = client.get_issue(issue_id)
            events_list = client.list_issue_events(issue_id, limit=events) if events > 0 else []

            if as_json:
                output = {
                    "issue": issue.model_dump(mode="json"),
                    "events": [e.model_dump(mode="json") for e in events_list],
                }
                click.echo(json.dumps(output, indent=2))
            else:
                click.echo(format_issue_detail(issue, events_list))

    except SentryClientError as e:
        raise click.ClickException(str(e)) from None
