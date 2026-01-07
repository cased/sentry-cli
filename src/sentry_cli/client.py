"""Sentry API client."""

import os
from typing import Any

import httpx

from sentry_cli.models import SentryEvent, SentryIssue, SentryProject


class SentryClientError(Exception):
    """Base exception for Sentry client errors."""


class SentryAuthError(SentryClientError):
    """Authentication error."""


class SentryNotFoundError(SentryClientError):
    """Resource not found error."""


class SentryClient:
    """Client for interacting with the Sentry API."""

    def __init__(
        self,
        auth_token: str | None = None,
        org: str | None = None,
        base_url: str | None = None,
    ) -> None:
        """Initialize the Sentry client.

        Args:
            auth_token: Sentry API auth token. Falls back to SENTRY_AUTH_TOKEN env var.
            org: Sentry organization slug. Falls back to SENTRY_ORG env var.
            base_url: Sentry base URL. Falls back to SENTRY_URL env var or https://sentry.io.
        """
        self.auth_token = auth_token or os.environ.get("SENTRY_AUTH_TOKEN")
        self.org = org or os.environ.get("SENTRY_ORG")
        self.base_url = (base_url or os.environ.get("SENTRY_URL", "https://sentry.io")).rstrip("/")

        if not self.auth_token:
            raise SentryClientError(
                "No auth token provided. Set SENTRY_AUTH_TOKEN environment variable "
                "or pass auth_token parameter."
            )

        if not self.org:
            raise SentryClientError(
                "No organization provided. Set SENTRY_ORG environment variable "
                "or pass org parameter."
            )

        self._client = httpx.Client(
            base_url=f"{self.base_url}/api/0",
            headers={
                "Authorization": f"Bearer {self.auth_token}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        """Make an API request.

        Args:
            method: HTTP method.
            path: API path.
            **kwargs: Additional arguments to pass to httpx.

        Returns:
            JSON response data.

        Raises:
            SentryAuthError: If authentication fails.
            SentryNotFoundError: If the resource is not found.
            SentryClientError: For other API errors.
        """
        response = self._client.request(method, path, **kwargs)

        if response.status_code == 401:
            raise SentryAuthError("Invalid authentication token.")
        elif response.status_code == 403:
            raise SentryAuthError("Access forbidden. Check your token permissions.")
        elif response.status_code == 404:
            raise SentryNotFoundError(f"Resource not found: {path}")
        elif response.status_code >= 400:
            raise SentryClientError(f"API error {response.status_code}: {response.text}")

        return response.json()

    def list_projects(self) -> list[SentryProject]:
        """List all projects in the organization.

        Returns:
            List of projects.
        """
        data = self._request("GET", f"/organizations/{self.org}/projects/")
        return [SentryProject(**p) for p in data]

    def list_issues(
        self,
        project: str | None = None,
        status: str = "unresolved",
        query: str | None = None,
        limit: int = 25,
    ) -> list[SentryIssue]:
        """List issues for a project.

        Args:
            project: Project slug. Falls back to SENTRY_PROJECT env var.
            status: Issue status filter (unresolved, resolved, ignored).
            query: Search query string.
            limit: Maximum number of issues to return.

        Returns:
            List of issues.
        """
        project = project or os.environ.get("SENTRY_PROJECT")

        params: dict[str, Any] = {
            "limit": min(limit, 100),
        }

        if project:
            params["project"] = project
            params["query"] = f"is:{status}"
        else:
            params["query"] = f"is:{status}"

        if query:
            params["query"] = f"{params['query']} {query}"

        data = self._request(
            "GET",
            f"/organizations/{self.org}/issues/",
            params=params,
        )
        return [SentryIssue(**i) for i in data]

    def get_issue(self, issue_id: str) -> SentryIssue:
        """Get details for a specific issue.

        Args:
            issue_id: Issue ID.

        Returns:
            Issue details.
        """
        data = self._request("GET", f"/organizations/{self.org}/issues/{issue_id}/")
        return SentryIssue(**data)

    def list_issue_events(self, issue_id: str, limit: int = 25) -> list[SentryEvent]:
        """List events for an issue.

        Args:
            issue_id: Issue ID.
            limit: Maximum number of events to return.

        Returns:
            List of events.
        """
        data = self._request(
            "GET",
            f"/organizations/{self.org}/issues/{issue_id}/events/",
            params={"limit": min(limit, 100)},
        )
        return [SentryEvent(**e) for e in data]

    def get_event(self, project: str, event_id: str) -> SentryEvent:
        """Get details for a specific event.

        Args:
            project: Project slug.
            event_id: Event ID.

        Returns:
            Event details.
        """
        data = self._request(
            "GET",
            f"/projects/{self.org}/{project}/events/{event_id}/",
        )
        return SentryEvent(**data)

    def get_latest_event(self, issue_id: str) -> SentryEvent:
        """Get the latest event for an issue.

        Args:
            issue_id: Issue ID.

        Returns:
            Latest event.
        """
        data = self._request(
            "GET",
            f"/organizations/{self.org}/issues/{issue_id}/events/latest/",
        )
        return SentryEvent(**data)

    def close(self) -> None:
        """Close the HTTP client."""
        self._client.close()

    def __enter__(self) -> "SentryClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()
