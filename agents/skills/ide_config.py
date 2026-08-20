"""
skills/ide_config.py

Read and write IDE configuration files.  Supports VS Code / Cursor (JSON-based)
and provides stubs for JetBrains XML config.

All paths are relative to the repo root's dotfiles/ directory.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DOTFILES_ROOT = _REPO_ROOT / "dotfiles"


def _abs(relative: str) -> Path:
    return _REPO_ROOT / relative


# ------------------------------------------------------------------ VS Code / Cursor

def load_vscode_settings(settings_ref: str) -> dict[str, Any]:
    p = _abs(settings_ref)
    if not p.exists():
        return {}
    return json.loads(p.read_text())


def save_vscode_settings(settings_ref: str, data: dict[str, Any]) -> None:
    p = _abs(settings_ref)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def merge_vscode_settings(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Shallow merge: override wins on key conflicts."""
    return {**base, **override}


def load_extensions_list(extensions_ref: str) -> list[str]:
    p = _abs(extensions_ref)
    if not p.exists():
        return []
    data = json.loads(p.read_text())
    if isinstance(data, list):
        return data
    return data.get("recommendations", [])


def save_extensions_list(extensions_ref: str, extensions: list[str]) -> None:
    p = _abs(extensions_ref)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"recommendations": sorted(set(extensions))}, indent=2) + "\n")


def generate_extensions_install_script(extensions: list[str], ide_type: str = "vscode") -> str:
    """Return a shell script that installs all extensions via the CLI."""
    cmd = "code" if ide_type in ("vscode", "cursor") else "code"
    lines = [f"{cmd} --install-extension {ext} --force" for ext in sorted(set(extensions))]
    return "#!/usr/bin/env bash\nset -euo pipefail\n\n" + "\n".join(lines) + "\n"


# ------------------------------------------------------------------ Copilot instructions

def load_copilot_instructions(ref: str) -> str:
    p = _abs(ref)
    return p.read_text() if p.exists() else ""


def save_copilot_instructions(ref: str, content: str) -> None:
    p = _abs(ref)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)


def render_copilot_instructions(profile: dict[str, Any], account: dict[str, Any]) -> str:
    """Generate a .github/copilot-instructions.md from profile data."""
    identity = profile.get("profile", {}).get("identity_and_canonical_information", {})
    career = profile.get("profile", {}).get("professional_identity_and_career", {})
    name = identity.get("preferred_display_name") or identity.get("full_name") or account.get("username", "")
    role = career.get("primary_role", "")
    tagline = profile.get("profile", {}).get("brand_public_presence_and_autonomy", {}).get("professional_tagline", "")

    return f"""# GitHub Copilot Custom Instructions

## About this workspace owner
- Name: {name}
- Role: {role}
- Account: @{account.get('username', '')} ({account.get('type', 'personal')})
{f'- Tagline: {tagline}' if tagline else ''}

## Copilot behaviour preferences
- Always write idiomatic, well-documented code.
- Prefer explicit error handling over silent failures.
- Default to privacy-preserving patterns; never suggest logging sensitive data.
- When in doubt, ask for clarification rather than assuming.
- Prefer established libraries; avoid introducing new dependencies without reason.
- Code should be testable and maintainable.

## Project context
This repository is part of a personal and enterprise GitHub account synchronisation
system.  It manages profile data, IDE configs, LLM wiring, and agent workflows.
Treat all secret references (token_ref, api_key_ref, etc.) as names only — never
suggest hardcoding actual secrets.
"""


# ------------------------------------------------------------------ JetBrains (stub)

def generate_jetbrains_xml_stub(ide_config: dict[str, Any]) -> str:
    """Return a minimal shared JetBrains settings XML stub."""
    plugins = "\n".join(
        f'    <plugin id="{p}" />' for p in ide_config.get("extensions", [])
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<application>
  <component name="PluginManager">
    <plugins>
{plugins}
    </plugins>
  </component>
</application>
"""


def save_jetbrains_xml(settings_ref: str, content: str) -> None:
    p = _abs(settings_ref)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content)
