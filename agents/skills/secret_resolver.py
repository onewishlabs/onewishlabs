"""
skills/secret_resolver.py

Maps secret reference names (stored in the registry) to the environment
variable values that GitHub Actions injects at runtime.

Rules:
- The actual secret VALUE is never logged, stored, or returned as a string in
  any structured output.
- This module only confirms PRESENCE and reads the value into memory for
  immediate API use.
- Callers must not cache or serialise the resolved value.
"""
from __future__ import annotations

import os
from typing import Any


def resolve(secret_ref: str) -> str:
    """Return the runtime value of a named secret/env-var.

    Raises KeyError if the secret is not present in the environment.
    """
    value = os.environ.get(secret_ref)
    if not value:
        raise KeyError(
            f"Secret '{secret_ref}' is not set in the environment. "
            "Ensure it is configured as a GitHub Actions secret and passed to this job."
        )
    return value


def is_present(secret_ref: str) -> bool:
    """Return True if the environment variable for this secret is non-empty."""
    return bool(os.environ.get(secret_ref))


def audit_secrets(registry: dict[str, Any]) -> dict[str, list[str]]:
    """Check which secret refs in the registry are present vs missing.

    Returns:
        {
            "present": [...],
            "missing": [...],
        }
    """
    present: list[str] = []
    missing: list[str] = []

    for account in registry.get("github_accounts", []):
        for ref_key in ("token_ref", "ssh_key_ref"):
            ref = account.get(ref_key)
            if ref:
                (present if is_present(ref) else missing).append(ref)

    for llm in registry.get("toolchain", {}).get("llms", []):
        ref = llm.get("api_key_ref")
        if ref:
            (present if is_present(ref) else missing).append(ref)

    for ds in registry.get("toolchain", {}).get("data_stores", []):
        ref = ds.get("connection_string_ref")
        if ref:
            (present if is_present(ref) else missing).append(ref)

    return {"present": sorted(set(present)), "missing": sorted(set(missing))}
