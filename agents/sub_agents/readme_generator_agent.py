"""
sub_agents/readme_generator_agent.py

Profile README Generator Agent (3f)

Builds a tailored GitHub profile README for each active account using:
  - The merged profile JSON (public_safe fields only)
  - Per-account settings from the registry

Output options:
  - Write locally to profile/<account_id>/README.md
  - Open a PR to the account's special profile repo (requires token)

Usage:
    python -m agents.sub_agents.readme_generator_agent [--dry-run] [--account-id ID]
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import (
    load_registry,
    load_merged_profile,
    get_active_accounts,
    get_account_by_id,
    get_public_safe_fields,
)
from agents.skills.secret_resolver import is_present
from agents.skills.github_api import GitHubClient

_REPO_ROOT = Path(__file__).resolve().parents[2]
_PROFILE_OUT = _REPO_ROOT / "profile" / "generated"


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _field(public_safe: list[dict], name: str, default: str = "") -> str:
    for f in public_safe:
        if f.get("field") == name:
            v = f.get("value", "")
            return str(v) if v else default
    return default


def generate_readme(account: dict, profile: dict) -> str:
    """Render a markdown README for the given account and merged profile."""
    public_safe = get_public_safe_fields(profile)
    identity = profile.get("profile", {}).get("identity_and_canonical_information", {})
    career = profile.get("profile", {}).get("professional_identity_and_career", {})
    brand = profile.get("profile", {}).get("brand_public_presence_and_autonomy", {})
    tech = profile.get("profile", {}).get("technical_skills_and_expertise", {})
    summary = profile.get("profile", {}).get("summary_and_reflection", {})

    name = (
        identity.get("preferred_display_name")
        or identity.get("full_name")
        or account.get("display_name")
        or account.get("username", "")
    )
    tagline = brand.get("professional_tagline") or career.get("primary_role") or ""
    elevator = summary.get("personal_elevator_pitch", "")
    role = career.get("primary_role", "")
    discipline = career.get("professional_discipline", "")
    languages: list[str] = tech.get("primary_languages", [])
    primary_github = identity.get("primary_github") or f"https://github.com/{account['username']}"
    website = identity.get("primary_website", "")
    linkedin = identity.get("primary_linkedin", "")

    lang_badges = " ".join(
        f"![{lang}](https://img.shields.io/badge/-{lang.replace(' ', '%20')}-informational?style=flat)"
        for lang in languages[:8]
    )

    website_line = f"- 🌐 [{website}]({website})" if website else ""
    linkedin_line = f"- 💼 [LinkedIn]({linkedin})" if linkedin else ""
    github_line = f"- 🐙 [GitHub]({primary_github})"

    links = "\n".join(filter(None, [github_line, website_line, linkedin_line]))

    account_type_badge = {
        "personal": "Personal",
        "enterprise": "Enterprise",
        "org": "Organization",
    }.get(account.get("type", "personal"), "")

    return f"""# Hi there, I'm {name} 👋

> {tagline}

{elevator or 'Welcome to my GitHub profile.'}

## 🛠 About Me

| | |
|---|---|
| Role | {role} |
| Discipline | {discipline} |
| Account type | {account_type_badge} |

## 💻 Tech Stack

{lang_badges or '_Configure your tech stack in the profile questionnaire._'}

## 🔗 Connect

{links}

---

<sub>This profile README was auto-generated on {_utcnow()} by the <a href="https://github.com/onewishlabs/onewishlabs">profile-agent-system</a>.</sub>
"""


def write_readme_locally(account: dict, content: str) -> Path:
    out_dir = _PROFILE_OUT / account["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / "README.md"
    out_file.write_text(content)
    return out_file


def push_readme_to_repo(account: dict, content: str) -> None:
    """Commit the README to the account's special profile repo via API."""
    token_ref = account.get("token_ref", "")
    profile_repo = account.get("profile_repo")
    username = account.get("username", "")
    if not token_ref or not profile_repo or not username:
        print(f"  Skipping API push for {account['id']}: missing token_ref or profile_repo.")
        return

    client = GitHubClient(token_ref)
    existing_sha = client.get_file_sha(username, profile_repo, "README.md")
    content_b64 = base64.b64encode(content.encode()).decode()
    client.create_or_update_file(
        owner=username,
        repo=profile_repo,
        path="README.md",
        message=f"chore: update profile README [{_utcnow()}]",
        content_b64=content_b64,
        sha=existing_sha,
    )
    print(f"  ✓ README pushed to {username}/{profile_repo}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Profile README Generator Agent")
    parser.add_argument("--dry-run", action="store_true", help="Write locally only; do not push")
    parser.add_argument("--account-id", default=None)
    parser.add_argument("--profile", default=None, help="Path to merged_profile.json")
    args = parser.parse_args()

    registry = load_registry()
    profile = load_merged_profile(args.profile)

    if args.account_id:
        account = get_account_by_id(registry, args.account_id)
        accounts = [account] if account else []
    else:
        accounts = get_active_accounts(registry)

    for account in accounts:
        print(f"Generating README for: {account['id']} (@{account['username']}) ...")
        content = generate_readme(account, profile)
        out_file = write_readme_locally(account, content)
        print(f"  ✓ Written to {out_file}")

        if not args.dry_run and is_present(account.get("token_ref", "")):
            push_readme_to_repo(account, content)


if __name__ == "__main__":
    main()
