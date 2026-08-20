"""
sub_agents/microsoft_wiring_agent.py

Microsoft Platform Wiring Agent

Configures and validates connectivity to:
  - Microsoft Graph API (M365 data, mail, calendar, files, SharePoint)
  - Power Apps / Power Platform
  - Copilot Studio / Azure AI Foundry
  - Azure OpenAI (M365 Copilot Business)
  - Microsoft Personal Copilot

All authentication uses OAuth2 Client Credentials flow (app-only) or
delegated flow depending on scope.  Tokens are fetched at runtime from
environment secrets — never stored.

Usage:
    python -m agents.sub_agents.microsoft_wiring_agent [--dry-run] [--account-id ID]
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import load_registry, get_active_accounts, get_account_by_id
from agents.skills.secret_resolver import is_present, resolve

_REPO_ROOT = Path(__file__).resolve().parents[2]
_MS_LOGIN = "https://login.microsoftonline.com"
_GRAPH_URL = "https://graph.microsoft.com/v1.0"


def _get_graph_token(tenant_id: str, client_id: str, client_secret: str) -> str:
    """Obtain a Microsoft Graph access token via client credentials."""
    url = f"{_MS_LOGIN}/{tenant_id}/oauth2/v2.0/token"
    body = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "client_id": client_id,
        "client_secret": client_secret,
        "scope": "https://graph.microsoft.com/.default",
    }).encode()
    req = urllib.request.Request(url, data=body, method="POST")
    with urllib.request.urlopen(req) as resp:
        data = json.loads(resp.read())
    return data["access_token"]


def _graph_get(token: str, path: str) -> dict[str, Any]:
    url = f"{_GRAPH_URL}{path}"
    req = urllib.request.Request(url, headers={"Authorization": f"token {token}", "Accept": "application/json"})
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def generate_graph_env_template(platform: dict[str, Any]) -> str:
    return f"""# Microsoft Graph / Azure AD — {platform.get('name', 'Microsoft')}
AZURE_AD_TENANT_ID=
AZURE_AD_CLIENT_ID=
AZURE_AD_CLIENT_SECRET=
AZURE_OPENAI_API_KEY=
AZURE_OPENAI_ENDPOINT=https://REPLACE.openai.azure.com
AZURE_AI_FOUNDRY_KEY=
AZURE_AI_FOUNDRY_ENDPOINT=https://REPLACE.cognitiveservices.azure.com
MS_COPILOT_PERSONAL_TOKEN_REF=
"""


def generate_graph_connection_config(platform: dict[str, Any]) -> dict[str, Any]:
    """Return a structured connection config for Graph (refs only, no values)."""
    return {
        "platform": "microsoft-graph",
        "auth_flow": "client_credentials",
        "tenant_id_env": platform.get("tenant_id_ref", "AZURE_AD_TENANT_ID"),
        "client_id_env": platform.get("client_id_ref", "AZURE_AD_CLIENT_ID"),
        "client_secret_env": platform.get("client_secret_ref", "AZURE_AD_CLIENT_SECRET"),
        "scopes": platform.get("scopes", []),
        "graph_base": _GRAPH_URL,
    }


def generate_copilot_studio_config(llm: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "copilot-studio",
        "endpoint_env": "AZURE_AI_FOUNDRY_ENDPOINT",
        "api_key_env": llm.get("api_key_ref", "AZURE_AI_FOUNDRY_KEY"),
        "model": llm.get("model", "gpt-4o"),
        "deployment": "REPLACE_WITH_DEPLOYMENT_NAME",
        "api_version": "2024-02-01",
    }


def generate_powerapps_config() -> dict[str, Any]:
    return {
        "platform": "power-apps",
        "environment_url": "https://REPLACE.crm.dynamics.com",
        "tenant_id_env": "AZURE_AD_TENANT_ID",
        "client_id_env": "AZURE_AD_CLIENT_ID",
        "client_secret_env": "AZURE_AD_CLIENT_SECRET",
        "dataverse_api_version": "v9.2",
    }


def wire_account(account: dict[str, Any], registry: dict[str, Any], dry_run: bool) -> dict[str, Any]:
    result: dict[str, Any] = {
        "account_id": account["id"],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "configs_generated": [],
        "connectivity": {},
        "issues": [],
    }

    platforms = {p["id"]: p for p in registry.get("toolchain", {}).get("external_platforms", [])}
    llms = {l["id"]: l for l in registry.get("toolchain", {}).get("llms", [])}

    graph_platform = platforms.get("microsoft-graph")
    if graph_platform:
        config = generate_graph_connection_config(graph_platform)

        # Test connectivity if secrets are available
        tenant_ref = graph_platform.get("tenant_id_ref", "AZURE_AD_TENANT_ID")
        client_id_ref = graph_platform.get("client_id_ref", "AZURE_AD_CLIENT_ID")
        client_secret_ref = graph_platform.get("client_secret_ref", "AZURE_AD_CLIENT_SECRET")

        all_present = all(is_present(r) for r in [tenant_ref, client_id_ref, client_secret_ref])
        if all_present and not dry_run:
            try:
                token = _get_graph_token(resolve(tenant_ref), resolve(client_id_ref), resolve(client_secret_ref))
                org = _graph_get(token, "/organization")
                result["connectivity"]["graph"] = "connected"
                result["connectivity"]["org"] = org.get("value", [{}])[0].get("displayName", "")
            except Exception as exc:
                result["connectivity"]["graph"] = f"error: {exc}"
                result["issues"].append(f"Graph connectivity failed: {exc}")
        else:
            result["connectivity"]["graph"] = "secrets_present" if all_present else "secrets_missing"

        # Write config
        config_path = _REPO_ROOT / "dotfiles" / account["id"] / "microsoft_graph_config.json"
        if not dry_run:
            config_path.parent.mkdir(parents=True, exist_ok=True)
            config_path.write_text(json.dumps(config, indent=2))
        result["configs_generated"].append(str(config_path.relative_to(_REPO_ROOT)))

    # Copilot Studio / Foundry
    cs_llm = llms.get("copilot-studio")
    if cs_llm and cs_llm.get("api_key_ref"):
        cs_config = generate_copilot_studio_config(cs_llm)
        cs_path = _REPO_ROOT / "dotfiles" / account["id"] / "copilot_studio_config.json"
        if not dry_run:
            cs_path.parent.mkdir(parents=True, exist_ok=True)
            cs_path.write_text(json.dumps(cs_config, indent=2))
        result["configs_generated"].append(str(cs_path.relative_to(_REPO_ROOT)))

    # Power Apps
    pa_config = generate_powerapps_config()
    pa_path = _REPO_ROOT / "dotfiles" / account["id"] / "powerapps_config.json"
    if not dry_run:
        pa_path.parent.mkdir(parents=True, exist_ok=True)
        pa_path.write_text(json.dumps(pa_config, indent=2))
    result["configs_generated"].append(str(pa_path.relative_to(_REPO_ROOT)))

    # .env.template fragment
    if graph_platform:
        env_fragment = generate_graph_env_template(graph_platform)
        env_path = _REPO_ROOT / "dotfiles" / account["id"] / "microsoft.env.template"
        if not dry_run:
            env_path.parent.mkdir(parents=True, exist_ok=True)
            env_path.write_text(env_fragment)
        result["configs_generated"].append(str(env_path.relative_to(_REPO_ROOT)))

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Microsoft Platform Wiring Agent")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--account-id", default=None)
    args = parser.parse_args()

    registry = load_registry()
    if args.account_id:
        account = get_account_by_id(registry, args.account_id)
        accounts = [account] if account else []
    else:
        # Only run for accounts with Microsoft LLMs linked
        ms_llm_ids = {"m365-copilot", "ms-copilot-personal", "copilot-studio", "copilot-business"}
        accounts = [
            a for a in get_active_accounts(registry)
            if set(a.get("linked_llms", [])) & ms_llm_ids
        ]

    all_results = []
    for account in accounts:
        print(f"Wiring Microsoft platforms for: {account['id']} ...")
        result = wire_account(account, registry, dry_run=args.dry_run)
        all_results.append(result)
        for cfg in result["configs_generated"]:
            print(f"  {'[dry-run] ' if args.dry_run else ''}✓ {cfg}")
        for issue in result["issues"]:
            print(f"  ⚠ {issue}")

    print("\n=== Microsoft Wiring Report ===")
    print(json.dumps(all_results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
