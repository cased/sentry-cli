"""Projects commands."""

import json

import click

from sentry_cli.client import SentryClient, SentryClientError
from sentry_cli.formatters.text import format_project_list


@click.group()
def projects() -> None:
    """Manage Sentry projects."""
    pass


@projects.command("list")
@click.option(
    "--json",
    "as_json",
    is_flag=True,
    help="Output as JSON",
)
@click.pass_context
def list_projects(ctx: click.Context, as_json: bool) -> None:
    """List available projects in your organization."""
    try:
        with SentryClient(org=ctx.obj.get("org"), base_url=ctx.obj.get("url")) as client:
            projects_list = client.list_projects()

            if as_json:
                click.echo(json.dumps([p.model_dump(mode="json") for p in projects_list], indent=2))
            else:
                click.echo(format_project_list(projects_list))

    except SentryClientError as e:
        raise click.ClickException(str(e)) from None
