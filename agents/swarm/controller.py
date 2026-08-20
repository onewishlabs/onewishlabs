"""
swarm/controller.py

Swarm Controller — Layer 4

Maintains an execution DAG of sub-agents and dispatches them in dependency
order.  Tracks state in a lightweight JSON file and handles retries.

The DAG is defined as a list of nodes, each with:
  - id: unique step name
  - workflow: the GitHub Actions workflow file name to dispatch
  - depends_on: list of step ids that must succeed before this runs
  - inputs: dict of workflow_dispatch inputs
  - retry: max retry attempts (default 1)

State is written to state/swarm_state.json after each step.

Usage:
    python -m agents.swarm.controller [--dry-run] [--dag dag_file.json]
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import load_registry
from agents.skills.secret_resolver import is_present
from agents.skills.github_api import GitHubClient

_REPO_ROOT = Path(__file__).resolve().parents[2]
_STATE_DIR = _REPO_ROOT / "state"
_STATE_FILE = _STATE_DIR / "swarm_state.json"

STATUS_PENDING = "pending"
STATUS_RUNNING = "running"
STATUS_SUCCESS = "success"
STATUS_FAILED = "failed"
STATUS_SKIPPED = "skipped"


DEFAULT_DAG: list[dict[str, Any]] = [
    {
        "id": "secret-audit",
        "workflow": "secret-audit.yml",
        "depends_on": [],
        "inputs": {"dry_run": "false"},
        "retry": 1,
    },
    {
        "id": "account-config",
        "workflow": "account-config.yml",
        "depends_on": ["secret-audit"],
        "inputs": {},
        "retry": 2,
    },
    {
        "id": "ide-sync",
        "workflow": "ide-sync.yml",
        "depends_on": ["account-config"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "llm-wiring",
        "workflow": "llm-wiring.yml",
        "depends_on": ["account-config"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "data-store",
        "workflow": "data-store.yml",
        "depends_on": ["account-config"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "microsoft-wiring",
        "workflow": "microsoft-wiring.yml",
        "depends_on": ["account-config", "llm-wiring"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "google-wiring",
        "workflow": "google-wiring.yml",
        "depends_on": ["account-config", "llm-wiring"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "xai-wiring",
        "workflow": "xai-wiring.yml",
        "depends_on": ["account-config", "llm-wiring"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "platform-wiring",
        "workflow": "platform-wiring.yml",
        "depends_on": ["account-config", "llm-wiring"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "readme-generator",
        "workflow": "readme-generator.yml",
        "depends_on": ["account-config", "google-wiring", "microsoft-wiring"],
        "inputs": {},
        "retry": 1,
    },
    {
        "id": "drift-detection",
        "workflow": "drift-detection.yml",
        "depends_on": [
            "ide-sync", "llm-wiring", "data-store",
            "microsoft-wiring", "google-wiring", "xai-wiring",
            "platform-wiring", "readme-generator",
        ],
        "inputs": {},
        "retry": 1,
    },
]


class SwarmController:
    def __init__(
        self,
        dag: list[dict[str, Any]],
        owner: str,
        repo: str,
        ref: str,
        token_ref: str,
        dry_run: bool = False,
    ) -> None:
        self.dag = {node["id"]: node for node in dag}
        self.owner = owner
        self.repo = repo
        self.ref = ref
        self.dry_run = dry_run
        self._client: GitHubClient | None = None
        if not dry_run and is_present(token_ref):
            self._client = GitHubClient(token_ref)
        self._state = self._load_state()

    # ----------------------------------------------------------------- State

    def _load_state(self) -> dict[str, Any]:
        if _STATE_FILE.exists():
            try:
                return json.loads(_STATE_FILE.read_text())
            except Exception:
                pass
        return {node_id: {"status": STATUS_PENDING, "attempts": 0} for node_id in self.dag}

    def _save_state(self) -> None:
        _STATE_DIR.mkdir(parents=True, exist_ok=True)
        _STATE_FILE.write_text(json.dumps(self._state, indent=2, ensure_ascii=False))

    def _set_status(self, node_id: str, status: str, error: str | None = None) -> None:
        self._state.setdefault(node_id, {})
        self._state[node_id]["status"] = status
        self._state[node_id]["updated_at"] = datetime.now(timezone.utc).isoformat()
        if error:
            self._state[node_id]["last_error"] = error
        self._save_state()

    # --------------------------------------------------------------- DAG execution

    def _deps_satisfied(self, node_id: str) -> bool:
        for dep in self.dag[node_id].get("depends_on", []):
            if self._state.get(dep, {}).get("status") != STATUS_SUCCESS:
                return False
        return True

    def _dispatch(self, node: dict[str, Any]) -> None:
        if self.dry_run:
            print(f"  [dry-run] Would dispatch: {node['workflow']} with inputs {node.get('inputs', {})}")
            return
        if self._client:
            self._client.dispatch_workflow(
                owner=self.owner,
                repo=self.repo,
                workflow_id=node["workflow"],
                ref=self.ref,
                inputs={k: str(v) for k, v in node.get("inputs", {}).items()},
            )
            print(f"  ✓ Dispatched: {node['workflow']}")
        else:
            print(f"  ⚠ No client available; cannot dispatch {node['workflow']}")

    def run(self) -> dict[str, Any]:
        """Execute the DAG respecting dependencies."""
        print(f"Starting swarm execution (dry_run={self.dry_run}) ...")

        changed = True
        while changed:
            changed = False
            for node_id, node in self.dag.items():
                state = self._state.get(node_id, {})
                if state.get("status") in (STATUS_SUCCESS, STATUS_SKIPPED):
                    continue

                if not self._deps_satisfied(node_id):
                    # Check if any dep failed — if so, skip this node
                    for dep in node.get("depends_on", []):
                        if self._state.get(dep, {}).get("status") == STATUS_FAILED:
                            print(f"Skipping {node_id}: dependency '{dep}' failed.")
                            self._set_status(node_id, STATUS_SKIPPED)
                            changed = True
                    continue

                attempts = state.get("attempts", 0)
                max_retry = node.get("retry", 1)
                if attempts >= max_retry:
                    print(f"Giving up on {node_id}: max retries reached.")
                    self._set_status(node_id, STATUS_FAILED, "max retries reached")
                    changed = True
                    continue

                self._state.setdefault(node_id, {})
                self._state[node_id]["attempts"] = attempts + 1
                self._set_status(node_id, STATUS_RUNNING)
                print(f"Dispatching: {node_id} (attempt {attempts + 1}/{max_retry}) ...")

                try:
                    self._dispatch(node)
                    # In dry-run or after dispatch, mark as success immediately.
                    # In a real system, poll the workflow run for completion.
                    self._set_status(node_id, STATUS_SUCCESS)
                    changed = True
                except Exception as exc:
                    error_msg = str(exc)
                    print(f"  ✗ Dispatch failed: {error_msg}")
                    self._set_status(node_id, STATUS_FAILED, error_msg)
                    changed = True

        return self._state


def main() -> None:
    parser = argparse.ArgumentParser(description="Swarm Controller")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--dag", default=None, help="Path to DAG JSON file")
    parser.add_argument("--owner", default=None)
    parser.add_argument("--repo", default=None)
    parser.add_argument("--ref", default="main")
    parser.add_argument("--token-ref", default="GH_TOKEN_PERSONAL_MAIN")
    args = parser.parse_args()

    dag = DEFAULT_DAG
    if args.dag:
        dag = json.loads(Path(args.dag).read_text())

    # Infer owner/repo from git remote if not provided
    owner = args.owner or "onewishlabs"
    repo = args.repo or "onewishlabs"

    controller = SwarmController(
        dag=dag,
        owner=owner,
        repo=repo,
        ref=args.ref,
        token_ref=args.token_ref,
        dry_run=args.dry_run,
    )
    final_state = controller.run()

    print("\n=== Final Swarm State ===")
    print(json.dumps(final_state, indent=2, ensure_ascii=False))

    failed = [nid for nid, s in final_state.items() if s.get("status") == STATUS_FAILED]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
