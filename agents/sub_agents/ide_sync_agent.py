"""
sub_agents/ide_sync_agent.py

IDE Config Sync Agent (3b)

For each active account → default_ide:
  1. Load the canonical dotfiles settings from dotfiles/<ide>/
  2. Merge LLM-specific settings for the account's linked LLMs
  3. Generate the Copilot custom instructions file
  4. Generate an extension install script
  5. (Optional) Commit updated dotfiles to a dotfiles branch or repo

Usage:
    python -m agents.sub_agents.ide_sync_agent [--dry-run] [--account-id ID]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import (
    load_registry,
    load_merged_profile,
    get_active_accounts,
    get_account_by_id,
    get_ide_config,
)
from agents.skills.ide_config import (
    load_vscode_settings,
    save_vscode_settings,
    merge_vscode_settings,
    save_extensions_list,
    generate_extensions_install_script,
    render_copilot_instructions,
    save_copilot_instructions,
    generate_jetbrains_xml_stub,
    save_jetbrains_xml,
)
from agents.skills.llm_router import build_vscode_llm_settings, get_llms_for_account

_REPO_ROOT = Path(__file__).resolve().parents[2]


def sync_vscode_or_cursor(account: dict, ide: dict, profile: dict, dry_run: bool) -> list[str]:
    """Sync VS Code / Cursor settings for an account. Returns list of actions."""
    actions: list[str] = []

    # Settings
    settings_ref = ide.get("settings_ref", "")
    if settings_ref:
        base = load_vscode_settings(settings_ref)
        llms = get_llms_for_account(
            {"toolchain": {"llms": _get_all_llms()}}, account
        )
        llm_settings = build_vscode_llm_settings(llms)
        merged = merge_vscode_settings(base, llm_settings)
        if not dry_run:
            save_vscode_settings(settings_ref, merged)
        actions.append(f"Settings merged → {settings_ref}")

    # Extensions
    ext_ref = ide.get("settings_ref", "").replace("settings.json", "extensions.json")
    desired_exts: list[str] = ide.get("extensions", [])
    if desired_exts and not dry_run:
        save_extensions_list(ext_ref, desired_exts)
        actions.append(f"Extensions list written → {ext_ref}")

    # Install script
    script = generate_extensions_install_script(desired_exts, ide_type=ide.get("type", "vscode"))
    script_path = _REPO_ROOT / "dotfiles" / ide.get("id", "vscode") / "install_extensions.sh"
    if not dry_run:
        script_path.parent.mkdir(parents=True, exist_ok=True)
        script_path.write_text(script)
        script_path.chmod(0o755)
    actions.append(f"Extension install script → {script_path.relative_to(_REPO_ROOT)}")

    # Copilot instructions
    ci_ref = ide.get("copilot_instructions_ref", "")
    if ci_ref:
        instructions = render_copilot_instructions(profile, account)
        if not dry_run:
            save_copilot_instructions(ci_ref, instructions)
        actions.append(f"Copilot instructions → {ci_ref}")

    return actions


def sync_jetbrains(account: dict, ide: dict, dry_run: bool) -> list[str]:
    actions: list[str] = []
    settings_ref = ide.get("settings_ref", "")
    if settings_ref:
        xml = generate_jetbrains_xml_stub(ide)
        if not dry_run:
            save_jetbrains_xml(settings_ref, xml)
        actions.append(f"JetBrains settings XML → {settings_ref}")
    return actions


def _get_all_llms() -> list[dict]:
    """Helper — load llms from registry without circular import."""
    from agents.skills.profile_reader import load_registry
    return load_registry().get("toolchain", {}).get("llms", [])


def main() -> None:
    parser = argparse.ArgumentParser(description="IDE Config Sync Agent")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--account-id", default=None)
    args = parser.parse_args()

    registry = load_registry()
    profile = load_merged_profile()

    if args.account_id:
        account = get_account_by_id(registry, args.account_id)
        accounts = [account] if account else []
    else:
        accounts = get_active_accounts(registry)

    for account in accounts:
        ide_id = account.get("default_ide")
        if not ide_id:
            print(f"Skipping {account['id']}: no default_ide set.")
            continue

        ide = get_ide_config(registry, ide_id)
        if not ide:
            print(f"Skipping {account['id']}: IDE '{ide_id}' not found in toolchain.")
            continue

        print(f"Syncing IDE '{ide_id}' for account {account['id']} ...")
        ide_type = ide.get("type", "vscode")

        if ide_type in ("vscode", "cursor"):
            actions = sync_vscode_or_cursor(account, ide, profile, dry_run=args.dry_run)
        elif ide_type == "jetbrains":
            actions = sync_jetbrains(account, ide, dry_run=args.dry_run)
        else:
            print(f"  ⚠ Unsupported IDE type: {ide_type}")
            continue

        for action in actions:
            print(f"  {'[dry-run] ' if args.dry_run else ''}✓ {action}")


if __name__ == "__main__":
    main()
