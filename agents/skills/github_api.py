"""
skills/github_api.py

Thin wrapper around the GitHub REST and GraphQL APIs with per-account
authentication.  Uses only the `requests` library (already common in CI
environments) and the standard urllib for lightweight usage.

Authentication: always resolved from the environment via secret_resolver —
never hard-coded.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any

from .secret_resolver import resolve

GITHUB_API = "https://api.github.com"
GITHUB_GRAPHQL = "https://api.github.com/graphql"


class GitHubClient:
    """Minimal GitHub API client scoped to a single account token."""

    def __init__(self, token_ref: str) -> None:
        self._token = resolve(token_ref)
        self._headers = {
            "Authorization": f"token {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "Content-Type": "application/json",
        }

    # ------------------------------------------------------------------ REST

    def get(self, path: str) -> dict[str, Any] | list[Any]:
        url = f"{GITHUB_API}{path}"
        req = urllib.request.Request(url, headers=self._headers)
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        url = f"{GITHUB_API}{path}"
        data = json.dumps(body).encode()
        req = urllib.request.Request(url, data=data, headers=self._headers, method="POST")
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())

    def patch(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        url = f"{GITHUB_API}{path}"
        data = json.dumps(body).encode()
        req = urllib.request.Request(url, data=data, headers=self._headers, method="PATCH")
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())

    def put(self, path: str, body: dict[str, Any] | None = None) -> Any:
        url = f"{GITHUB_API}{path}"
        data = json.dumps(body).encode() if body else b""
        req = urllib.request.Request(url, data=data, headers=self._headers, method="PUT")
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return json.loads(raw) if raw else {}

    # --------------------------------------------------------------- GraphQL

    def graphql(self, query: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = {"query": query, "variables": variables or {}}
        data = json.dumps(payload).encode()
        req = urllib.request.Request(
            GITHUB_GRAPHQL, data=data, headers=self._headers, method="POST"
        )
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
        if "errors" in result:
            raise RuntimeError(f"GraphQL errors: {result['errors']}")
        return result.get("data", {})

    # ---------------------------------------------------------- High-level helpers

    def get_authenticated_user(self) -> dict[str, Any]:
        return self.get("/user")

    def list_repos(self, username: str, per_page: int = 100) -> list[dict[str, Any]]:
        return self.get(f"/users/{username}/repos?per_page={per_page}&type=all")

    def get_repo(self, owner: str, repo: str) -> dict[str, Any]:
        return self.get(f"/repos/{owner}/{repo}")

    def list_secrets(self, owner: str, repo: str) -> list[str]:
        """Return the names (not values) of secrets defined on a repo."""
        result = self.get(f"/repos/{owner}/{repo}/actions/secrets")
        return [s["name"] for s in result.get("secrets", [])]

    def list_org_secrets(self, org: str) -> list[str]:
        result = self.get(f"/orgs/{org}/actions/secrets")
        return [s["name"] for s in result.get("secrets", [])]

    def create_or_update_file(
        self,
        owner: str,
        repo: str,
        path: str,
        message: str,
        content_b64: str,
        sha: str | None = None,
        branch: str = "main",
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "message": message,
            "content": content_b64,
            "branch": branch,
        }
        if sha:
            body["sha"] = sha
        return self.put(f"/repos/{owner}/{repo}/contents/{path}", body)

    def create_issue(
        self, owner: str, repo: str, title: str, body: str, labels: list[str] | None = None
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"title": title, "body": body}
        if labels:
            payload["labels"] = labels
        return self.post(f"/repos/{owner}/{repo}/issues", payload)

    def dispatch_workflow(
        self, owner: str, repo: str, workflow_id: str, ref: str, inputs: dict[str, str] | None = None
    ) -> None:
        self.post(
            f"/repos/{owner}/{repo}/actions/workflows/{workflow_id}/dispatches",
            {"ref": ref, "inputs": inputs or {}},
        )

    def get_file_sha(self, owner: str, repo: str, path: str, branch: str = "main") -> str | None:
        """Return the blob SHA of an existing file, or None if it doesn't exist."""
        try:
            result = self.get(f"/repos/{owner}/{repo}/contents/{path}?ref={branch}")
            return result.get("sha")
        except Exception:
            return None
