"""
skills/profile_reader.py

Loads, validates, and provides typed access to the merged profile JSON and the
account registry JSON.  This is the canonical way for any agent or skill to
read configuration — do NOT open these files directly.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


_REPO_ROOT = Path(__file__).resolve().parents[2]


def _resolve(path_hint: str | Path | None, default: Path) -> Path:
    if path_hint:
        p = Path(path_hint)
        return p if p.is_absolute() else _REPO_ROOT / p
    return default


def load_registry(path: str | Path | None = None) -> dict[str, Any]:
    """Return the parsed account registry dict."""
    p = _resolve(path, _REPO_ROOT / "registry" / "account_registry.json")
    if not p.exists():
        raise FileNotFoundError(f"Account registry not found: {p}")
    return json.loads(p.read_text())


def load_merged_profile(path: str | Path | None = None) -> dict[str, Any]:
    """Return the parsed merged profile dict.  Returns an empty shell if missing."""
    default = _REPO_ROOT / "profile" / "merged_profile.json"
    p = _resolve(path, default)
    if not p.exists():
        return {"metadata": {}, "privacy": {}, "profile": {}, "conflicts": []}
    return json.loads(p.read_text())


def get_active_accounts(registry: dict[str, Any]) -> list[dict[str, Any]]:
    """Return only accounts where active != False."""
    return [a for a in registry.get("github_accounts", []) if a.get("active", True)]


def get_account_by_id(registry: dict[str, Any], account_id: str) -> dict[str, Any] | None:
    for a in registry.get("github_accounts", []):
        if a.get("id") == account_id:
            return a
    return None


def get_ide_config(registry: dict[str, Any], ide_id: str) -> dict[str, Any] | None:
    for ide in registry.get("toolchain", {}).get("ides", []):
        if ide.get("id") == ide_id:
            return ide
    return None


def get_llm_config(registry: dict[str, Any], llm_id: str) -> dict[str, Any] | None:
    for llm in registry.get("toolchain", {}).get("llms", []):
        if llm.get("id") == llm_id:
            return llm
    return None


def get_data_store_config(registry: dict[str, Any], store_id: str) -> dict[str, Any] | None:
    for ds in registry.get("toolchain", {}).get("data_stores", []):
        if ds.get("id") == store_id:
            return ds
    return None


def get_public_safe_fields(profile: dict[str, Any]) -> list[dict[str, Any]]:
    """Return all privacy.public_safe field records from the merged profile."""
    return profile.get("privacy", {}).get("public_safe", [])
