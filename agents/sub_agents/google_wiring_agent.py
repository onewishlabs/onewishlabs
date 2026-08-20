"""
sub_agents/google_wiring_agent.py

Google Platform Wiring Agent

Configures and validates connectivity to:
  - Google Workspace (Gmail, Drive, Calendar, Admin SDK)
  - Google Gemini Pro API (personal + business accounts)
  - Google Cloud Platform (APIs, service accounts)
  - Merges 713rbailey@gmail.com and connectedaiventures@gmail.com Gemini Pro
    accounts → linked to rbailey@powerconnection.com

Usage:
    python -m agents.sub_agents.google_wiring_agent [--dry-run] [--account-id ID]
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import load_registry, get_active_accounts, get_account_by_id
from agents.skills.secret_resolver import is_present

_REPO_ROOT = Path(__file__).resolve().parents[2]
_GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"
_GOOGLE_CLOUD_BASE = "https://cloudresourcemanager.googleapis.com/v1"


def generate_workspace_config(account: dict[str, Any], sa_ref: str) -> dict[str, Any]:
    return {
        "account_id": account["id"],
        "email": account.get("primary_email", ""),
        "platform": "google-workspace",
        "service_account_key_env": sa_ref,
        "scopes": [
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/drive",
            "https://www.googleapis.com/auth/calendar",
            "https://www.googleapis.com/auth/admin.directory.user",
        ],
        "domain": account.get("primary_email", "").split("@")[-1],
    }


def generate_gemini_config(llm: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "google-gemini",
        "api_key_env": llm.get("api_key_ref", ""),
        "model": llm.get("model", "gemini-1.5-pro"),
        "base_url": _GEMINI_BASE,
        "context_window": llm.get("context_window", 2000000),
        "capabilities": ["text", "code", "vision", "long-context", "file-upload"],
        "continue_model_config": {
            "title": llm.get("name", "Gemini"),
            "provider": "google",
            "model": llm.get("model", "gemini-1.5-pro"),
            "apiKeyEnvVar": llm.get("api_key_ref", ""),
        },
    }


def generate_gemini_merge_plan(registry: dict[str, Any]) -> dict[str, Any]:
    """
    Describes how to merge both Gmail Gemini Pro accounts into powerconnection.
    Both 713rbailey@gmail.com and connectedaiventures@gmail.com Gemini Pro
    subscriptions should be accessible from rbailey@powerconnection.com.
    """
    return {
        "merge_description": (
            "Google One / Gemini Pro subscriptions from 713rbailey@gmail.com and "
            "connectedaiventures@gmail.com are merged/linked to rbailey@powerconnection.com. "
            "Use separate API keys (GOOGLE_AI_API_KEY_PERSONAL and GOOGLE_AI_API_KEY_BUSINESS) "
            "to call Gemini from each context."
        ),
        "source_accounts": [
            {"email": "713rbailey@gmail.com", "api_key_ref": "GOOGLE_AI_API_KEY_PERSONAL"},
            {"email": "connectedaiventures@gmail.com", "api_key_ref": "GOOGLE_AI_API_KEY_BUSINESS"},
        ],
        "target_account": "rbailey@powerconnection.com",
        "action_items": [
            "Verify Google One account family sharing is active between Gmail accounts.",
            "Add 713rbailey@gmail.com as a delegate or managed account under powerconnection.com Google Workspace.",
            "Add connectedaiventures@gmail.com as a Google Workspace group member.",
            "Configure AI Studio (aistudio.google.com) to use both API keys in separate projects.",
            "In Vertex AI / Google Cloud, create two projects: one per Gmail identity.",
        ],
    }


def generate_cloud_config(platform: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "google-cloud",
        "api_key_env": platform.get("api_key_ref", "GOOGLE_CLOUD_API_KEY"),
        "service_account_env": platform.get("service_account_ref", "GOOGLE_CLOUD_SA_KEY"),
        "project_id_env": platform.get("project_id_ref", "GOOGLE_CLOUD_PROJECT_ID"),
        "enabled_apis": [
            "generativelanguage.googleapis.com",
            "aiplatform.googleapis.com",
            "storage.googleapis.com",
            "drive.googleapis.com",
            "gmail.googleapis.com",
            "calendar-json.googleapis.com",
            "admin.googleapis.com",
        ],
    }


def generate_google_env_template() -> str:
    return """# Google Platform — AI, Workspace, Cloud
# Personal Gemini (713rbailey@gmail.com)
GOOGLE_AI_API_KEY_PERSONAL=

# Business Gemini (connectedaiventures@gmail.com → powerconnection.com)
GOOGLE_AI_API_KEY_BUSINESS=

# Google Cloud Platform
GOOGLE_CLOUD_API_KEY=
GOOGLE_CLOUD_PROJECT_ID=
# Path to service account JSON (do NOT commit the actual JSON)
GOOGLE_CLOUD_SA_KEY_PATH=/path/to/service-account.json

# Google Workspace (713rbailey)
GOOGLE_WORKSPACE_SA_KEY_713=
# Google Workspace (connectedaiventures)
GOOGLE_WORKSPACE_SA_KEY_CONNECTEDAI=
"""


def wire_account(account: dict[str, Any], registry: dict[str, Any], dry_run: bool) -> dict[str, Any]:
    result: dict[str, Any] = {
        "account_id": account["id"],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "configs_generated": [],
        "issues": [],
    }

    platforms = {p["id"]: p for p in registry.get("toolchain", {}).get("external_platforms", [])}
    llms_map = {l["id"]: l for l in registry.get("toolchain", {}).get("llms", [])}
    data_stores = {d["id"]: d for d in registry.get("toolchain", {}).get("data_stores", [])}
    out_dir = _REPO_ROOT / "dotfiles" / account["id"]

    def write(filename: str, content: Any) -> None:
        if dry_run:
            result["configs_generated"].append(f"[dry-run] {filename}")
            return
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / filename
        if isinstance(content, dict):
            path.write_text(json.dumps(content, indent=2) + "\n")
        else:
            path.write_text(str(content))
        result["configs_generated"].append(str(path.relative_to(_REPO_ROOT)))

    # Workspace configs
    for ds_id in account.get("linked_data_stores", []):
        ds = data_stores.get(ds_id)
        if ds and "google-workspace" in ds_id:
            ws_config = generate_workspace_config(account, ds.get("connection_string_ref", ""))
            write(f"google_workspace_{ds_id.replace('-', '_')}.json", ws_config)

    # Gemini configs
    for llm_id in account.get("linked_llms", []):
        if "gemini" in llm_id:
            llm = llms_map.get(llm_id)
            if llm:
                gem_config = generate_gemini_config(llm)
                write(f"gemini_{llm_id.replace('-', '_')}_config.json", gem_config)

    # Cloud platform config
    cloud_p = platforms.get("google-cloud")
    if cloud_p:
        cloud_config = generate_cloud_config(cloud_p)
        write("google_cloud_config.json", cloud_config)

    # Merge plan for accounts that receive both Gmail Gemini streams
    if account["id"] == "enterprise-powerconnection":
        merge_plan = generate_gemini_merge_plan(registry)
        write("gemini_merge_plan.json", merge_plan)

    # .env.template fragment
    write("google.env.template", generate_google_env_template())

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Google Platform Wiring Agent")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--account-id", default=None)
    args = parser.parse_args()

    registry = load_registry()
    google_llm_ids = {"gemini-personal", "gemini-business"}

    if args.account_id:
        account = get_account_by_id(registry, args.account_id)
        accounts = [account] if account else []
    else:
        accounts = [
            a for a in get_active_accounts(registry)
            if set(a.get("linked_llms", [])) & google_llm_ids
            or any("google" in d for d in a.get("linked_data_stores", []))
        ]

    all_results = []
    for account in accounts:
        print(f"Wiring Google platforms for: {account['id']} (@{account.get('username', '')}) ...")
        result = wire_account(account, registry, dry_run=args.dry_run)
        all_results.append(result)
        for cfg in result["configs_generated"]:
            print(f"  ✓ {cfg}")
        for issue in result["issues"]:
            print(f"  ⚠ {issue}")

    print("\n=== Google Wiring Report ===")
    print(json.dumps(all_results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
