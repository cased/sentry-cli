"""Main CLI entry point."""

import os
import sys

import click
from dotenv import load_dotenv

from sentry_cli import __version__
from sentry_cli.commands.context import context
from sentry_cli.commands.events import events
from sentry_cli.commands.issues import issues
from sentry_cli.commands.projects import projects

# Load .env file if present
load_dotenv()


@click.group()
@click.version_option(version=__version__, prog_name="sentry-cli")
@click.option(
    "--org",
    envvar="SENTRY_ORG",
    help="Sentry organization slug (env: SENTRY_ORG)",
)
@click.option(
    "--url",
    envvar="SENTRY_URL",
    default="https://sentry.io",
    help="Sentry base URL (env: SENTRY_URL)",
)
@click.pass_context
def cli(ctx: click.Context, org: str | None, url: str) -> None:
    """Sentry CLI - Fetch error data for AI-assisted debugging.

    Use this tool to retrieve Sentry issues and events in a format
    optimized for Claude Code to analyze and help fix.
    """
    ctx.ensure_object(dict)
    ctx.obj["org"] = org
    ctx.obj["url"] = url

    # Check for auth token early
    if not os.environ.get("SENTRY_AUTH_TOKEN"):
        click.echo(
            click.style("Warning: ", fg="yellow")
            + "SENTRY_AUTH_TOKEN not set. Commands will fail without authentication.",
            err=True,
        )


# Register command groups
cli.add_command(issues)
cli.add_command(events)
cli.add_command(projects)
cli.add_command(context)


def main() -> None:
    """Entry point for the CLI."""
    try:
        cli()
    except Exception as e:
        click.echo(click.style(f"Error: {e}", fg="red"), err=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
