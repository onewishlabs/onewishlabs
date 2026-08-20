"""
sub_agents/llm_wiring_agent.py

LLM Context Wiring Agent (3c)

For each active account:
  1. Generates a .env.template with all LLM and data store env var stubs.
  2. Writes per-account VS Code / Cursor settings with LLM endpoints.
  3. Writes a .github/copilot-instructions.md for each account's repos
     (dry-run: writes locally; live: commits via API).

Usage:
    python -m agents.sub_agents.llm_wiring_agent [--dry-run] [--account-id ID]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import (
    load_registry,
    load_merged_profile,
    get_active_accounts,
    get_account_by_id,
)
from agents.skills.llm_router import build_env_template, get_llms_for_account, build_vscode_llm_settings
from agents.skills.ide_config import render_copilot_instructions, save_copilot_instructions

_REPO_ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    parser = argparse.ArgumentParser(description="LLM Context Wiring Agent")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--account-id", default=None)
    args = parser.parse_args()

    registry = load_registry()
    profile = load_merged_profile()

    # Generate global .env.template once
    env_template = build_env_template(registry)
    env_path = _REPO_ROOT / ".env.template"
    if not args.dry_run:
        env_path.write_text(env_template)
        print(f"✓ Written .env.template → {env_path}")
    else:
        print(f"[dry-run] Would write .env.template ({len(env_template)} chars)")

    # Per-account wiring
    if args.account_id:
        account = get_account_by_id(registry, args.account_id)
        accounts = [account] if account else []
    else:
        accounts = get_active_accounts(registry)

    for account in accounts:
        print(f"\nWiring LLMs for account: {account['id']} (@{account['username']}) ...")
        llms = get_llms_for_account(registry, account)

        if not llms:
            print("  No linked LLMs — skipping.")
            continue

        # VS Code / Cursor LLM settings fragment
        llm_settings = build_vscode_llm_settings(llms)
        settings_out = _REPO_ROOT / "dotfiles" / account.get("default_ide", "vscode") / "llm_settings.json"
        if not args.dry_run:
            settings_out.parent.mkdir(parents=True, exist_ok=True)
            settings_out.write_text(
                __import__("json").dumps(llm_settings, indent=2, ensure_ascii=False) + "\n"
            )
            print(f"  ✓ LLM settings fragment → {settings_out.relative_to(_REPO_ROOT)}")
        else:
            print(f"  [dry-run] Would write LLM settings to {settings_out.relative_to(_REPO_ROOT)}")

        # Copilot instructions for this account
        ci_ref = (
            _REPO_ROOT / "dotfiles" / account.get("default_ide", "vscode") / "copilot-instructions.md"
        )
        instructions = render_copilot_instructions(profile, account)
        if not args.dry_run:
            ci_ref.parent.mkdir(parents=True, exist_ok=True)
            ci_ref.write_text(instructions)
            print(f"  ✓ Copilot instructions → {ci_ref.relative_to(_REPO_ROOT)}")
        else:
            print(f"  [dry-run] Would write Copilot instructions to {ci_ref.relative_to(_REPO_ROOT)}")

        # List LLMs enabled for this account
        for llm in llms:
            status = "✓ enabled" if llm.get("enabled", True) else "✗ disabled"
            print(f"  {status} — {llm['name']} ({llm['provider']})")


if __name__ == "__main__":
    main()
