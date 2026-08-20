"""
sub_agents/data_store_agent.py

Data Store Connectivity Agent (3d)

For each active account and its linked data stores:
  1. Verifies the connection string secret ref exists in the environment.
  2. Generates a per-account .env.template fragment.
  3. Outputs a connectivity report.

Note: This agent never reads actual connection strings — only checks for
secret presence using the ref names in the registry.

Usage:
    python -m agents.sub_agents.data_store_agent [--dry-run] [--account-id ID]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import (
    load_registry,
    get_active_accounts,
    get_account_by_id,
    get_data_store_config,
)
from agents.skills.secret_resolver import is_present

_REPO_ROOT = Path(__file__).resolve().parents[2]


def check_data_stores(account: dict, registry: dict, dry_run: bool) -> dict:
    findings: dict = {
        "account_id": account["id"],
        "username": account["username"],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "data_stores": [],
    }

    linked_ids: list[str] = account.get("linked_data_stores", [])
    if not linked_ids:
        findings["data_stores"].append({"note": "No linked data stores configured."})
        return findings

    env_lines: list[str] = [
        f"# .env fragment for account: {account['username']}",
        "",
    ]

    for store_id in linked_ids:
        ds = get_data_store_config(registry, store_id)
        if not ds:
            findings["data_stores"].append({"store_id": store_id, "error": "Not found in registry"})
            continue

        ref = ds.get("connection_string_ref", "")
        env_var = ds.get("env_var_name", ref)
        present = is_present(ref) if ref else False

        entry: dict = {
            "store_id": store_id,
            "name": ds.get("name"),
            "type": ds.get("type"),
            "env_var": env_var,
            "secret_ref": ref,
            "secret_present": present,
            "enabled": ds.get("enabled", True),
        }

        if not present:
            entry["warning"] = (
                f"Secret '{ref}' is not set. Add it as a GitHub Actions secret."
            )

        findings["data_stores"].append(entry)
        env_lines.append(f"# {ds.get('name')} ({ds.get('type')})")
        env_lines.append(f"{env_var}=\n")

    # Write per-account env fragment
    frag_path = _REPO_ROOT / "dotfiles" / account["id"] / ".env.template"
    if not dry_run:
        frag_path.parent.mkdir(parents=True, exist_ok=True)
        frag_path.write_text("\n".join(env_lines))
        findings["env_fragment_written"] = str(frag_path.relative_to(_REPO_ROOT))

    return findings


def main() -> None:
    parser = argparse.ArgumentParser(description="Data Store Connectivity Agent")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--account-id", default=None)
    args = parser.parse_args()

    registry = load_registry()

    if args.account_id:
        account = get_account_by_id(registry, args.account_id)
        accounts = [account] if account else []
    else:
        accounts = get_active_accounts(registry)

    all_findings = []
    for account in accounts:
        print(f"Checking data stores for: {account['id']} (@{account['username']}) ...")
        findings = check_data_stores(account, registry, dry_run=args.dry_run)
        all_findings.append(findings)
        for ds in findings["data_stores"]:
            status = "✓" if ds.get("secret_present") else "✗"
            name = ds.get("name", ds.get("store_id", "?"))
            print(f"  {status} {name}: {ds.get('env_var', '')}")
            if ds.get("warning"):
                print(f"    ⚠ {ds['warning']}")

    print("\n=== Data Store Report ===")
    print(json.dumps(all_findings, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
