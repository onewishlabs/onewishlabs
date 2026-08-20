"""
skills/__init__.py

Convenience re-exports for the skills library.
"""
from .profile_reader import (
    load_registry,
    load_merged_profile,
    get_active_accounts,
    get_account_by_id,
    get_ide_config,
    get_llm_config,
    get_data_store_config,
    get_public_safe_fields,
)
from .secret_resolver import resolve, is_present, audit_secrets
from .llm_router import (
    get_base_url,
    build_env_template,
    build_vscode_llm_settings,
    get_llms_for_account,
)

__all__ = [
    "load_registry",
    "load_merged_profile",
    "get_active_accounts",
    "get_account_by_id",
    "get_ide_config",
    "get_llm_config",
    "get_data_store_config",
    "get_public_safe_fields",
    "resolve",
    "is_present",
    "audit_secrets",
    "get_base_url",
    "build_env_template",
    "build_vscode_llm_settings",
    "get_llms_for_account",
]
