"""
sub_agents/platform_wiring_agent.py

Multi-Platform Wiring Agent

Generates connection configs and .env.template entries for:
  - Manus AI Agent
  - Perplexity AI (Web + Computer Use)
  - Meta AI (Llama)
  - Replit Platform + AI
  - AntiGravity IDE + AI
  - NetZero Lending.io API
  - ChatGPT Pro / OpenAI
  - Anthropic Claude

Each platform gets:
  1. A JSON config stub (no secret values — env ref names only)
  2. A Continue.dev model entry (for IDE integration)
  3. An .env.template fragment
  4. A usage example

Usage:
    python -m agents.sub_agents.platform_wiring_agent [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import load_registry
from agents.skills.secret_resolver import is_present

_REPO_ROOT = Path(__file__).resolve().parents[2]


PLATFORM_CONFIGS: dict[str, dict[str, Any]] = {
    "manus": {
        "name": "Manus AI Agent",
        "base_url": "https://api.manus.im/v1",
        "api_key_env": "MANUS_API_KEY",
        "capabilities": ["autonomous-agent", "computer-use", "web-browsing", "code-execution"],
        "continue_config": {
            "title": "Manus AI",
            "provider": "openai",
            "model": "manus-1",
            "apiBase": "https://api.manus.im/v1",
            "apiKeyEnvVar": "MANUS_API_KEY",
        },
        "env_template": "# Manus AI Agent\nMANUS_API_KEY=\n",
        "setup_notes": [
            "Sign in at manus.im and generate an API key.",
            "Set MANUS_API_KEY in GitHub Secrets.",
            "Manus supports autonomous multi-step tasks; use for long-running agent workflows.",
        ],
    },
    "perplexity": {
        "name": "Perplexity AI (Web + Computer Use)",
        "base_url": "https://api.perplexity.ai",
        "api_key_env": "PERPLEXITY_API_KEY",
        "capabilities": ["web-search", "real-time-information", "computer-use", "citation"],
        "models": {
            "web": "llama-3.1-sonar-huge-128k-online",
            "computer": "llama-3.1-sonar-huge-128k-online",
        },
        "continue_config": {
            "title": "Perplexity Sonar",
            "provider": "openai",
            "model": "llama-3.1-sonar-huge-128k-online",
            "apiBase": "https://api.perplexity.ai",
            "apiKeyEnvVar": "PERPLEXITY_API_KEY",
        },
        "env_template": "# Perplexity AI\nPERPLEXITY_API_KEY=\n",
        "setup_notes": [
            "Sign in at perplexity.ai and go to API settings.",
            "Generate an API key and set PERPLEXITY_API_KEY in GitHub Secrets.",
            "Perplexity Computer is a separate product — enable at perplexity.ai/computer.",
            "Best for real-time search, research tasks, and cited answers.",
        ],
    },
    "meta-ai": {
        "name": "Meta AI (Llama 3)",
        "base_url": "https://api.meta.ai/v1",
        "api_key_env": "META_AI_API_KEY",
        "capabilities": ["text", "code", "vision", "multilingual"],
        "models": {
            "flagship": "llama-3.1-405b",
            "fast": "llama-3.1-70b",
        },
        "continue_config": {
            "title": "Meta Llama 3.1",
            "provider": "openai",
            "model": "llama-3.1-405b",
            "apiBase": "https://api.meta.ai/v1",
            "apiKeyEnvVar": "META_AI_API_KEY",
        },
        "env_template": "# Meta AI (Llama)\nMETA_AI_API_KEY=\n",
        "setup_notes": [
            "Access Meta AI API via ai.meta.com or through Azure/AWS Llama deployments.",
            "Alternatively use Together AI, Groq, or Fireworks as inference providers.",
            "Set META_AI_API_KEY in GitHub Secrets.",
        ],
    },
    "replit": {
        "name": "Replit Platform + AI",
        "base_url": "https://replit.com/api/v0",
        "api_key_env": "REPLIT_API_KEY",
        "capabilities": ["cloud-ide", "deployment", "ai-code-generation", "database"],
        "continue_config": {
            "title": "Replit AI",
            "provider": "replit",
            "model": "replit-code-v1-5",
            "apiKeyEnvVar": "REPLIT_API_KEY",
        },
        "env_template": "# Replit\nREPLIT_API_KEY=\nREPLIT_DB_URL=\n",
        "replit_config": {
            "run": "python main.py",
            "language": "python3",
            "entrypoint": "main.py",
        },
        "setup_notes": [
            "Generate a Replit API token at replit.com/account.",
            "Set REPLIT_API_KEY in GitHub Secrets.",
            "Use Replit for quick prototyping and sharing dev environments.",
            "The .replit file in dotfiles/replit/ is synced by the IDE agent.",
        ],
    },
    "antigravity": {
        "name": "AntiGravity IDE + AI",
        "api_key_env": "ANTIGRAVITY_API_KEY",
        "capabilities": ["ai-assisted-development", "code-generation", "refactoring"],
        "continue_config": {
            "title": "AntiGravity AI",
            "provider": "openai",
            "model": "antigravity-1",
            "apiKeyEnvVar": "ANTIGRAVITY_API_KEY",
        },
        "env_template": "# AntiGravity IDE\nANTIGRAVITY_API_KEY=\n",
        "setup_notes": [
            "Obtain AntiGravity API key from your AntiGravity account.",
            "Set ANTIGRAVITY_API_KEY in GitHub Secrets.",
            "AntiGravity config is synced via dotfiles/antigravity/config.json.",
        ],
    },
    "netzero-lending": {
        "name": "NetZero Lending.io",
        "base_url": "https://api.netzero.lending.io/v1",
        "api_key_env": "NETZERO_API_KEY",
        "db_env": "NETZERO_DB_URL",
        "capabilities": ["lending-platform", "loan-management", "borrower-data", "reporting"],
        "env_template": "# NetZero Lending.io\nNETZERO_API_KEY=\nNETZERO_DB_URL=\n",
        "setup_notes": [
            "Obtain API credentials from the NetZero Lending admin portal.",
            "Set NETZERO_API_KEY and NETZERO_DB_URL in GitHub Secrets.",
            "Use for automated loan pipeline reporting and data sync.",
        ],
    },
    "openai-chatgpt-pro": {
        "name": "ChatGPT Pro + OpenAI API",
        "base_url": "https://api.openai.com/v1",
        "api_key_env": "OPENAI_API_KEY",
        "capabilities": ["text", "code", "vision", "function-calling", "assistants", "codex"],
        "models": {
            "flagship": "gpt-4o",
            "reasoning": "o1",
            "codex": "codex-mini-latest",
            "embedding": "text-embedding-3-large",
        },
        "continue_config": {
            "title": "GPT-4o",
            "provider": "openai",
            "model": "gpt-4o",
            "apiKeyEnvVar": "OPENAI_API_KEY",
        },
        "env_template": "# OpenAI / ChatGPT Pro\nOPENAI_API_KEY=\nOPENAI_ORG_ID=\n",
        "setup_notes": [
            "Generate API key at platform.openai.com.",
            "Set OPENAI_API_KEY (and optionally OPENAI_ORG_ID) in GitHub Secrets.",
            "ChatGPT Pro subscription is separate from the API — both use the same key.",
            "Codex CLI uses codex-mini-latest model.",
        ],
    },
    "anthropic-claude": {
        "name": "Anthropic Claude",
        "base_url": "https://api.anthropic.com",
        "api_key_env": "ANTHROPIC_API_KEY",
        "capabilities": ["text", "code", "vision", "long-context", "computer-use"],
        "models": {
            "sonnet": "claude-sonnet-4-5",
            "haiku": "claude-haiku-3",
        },
        "continue_config": {
            "title": "Claude Sonnet",
            "provider": "anthropic",
            "model": "claude-sonnet-4-5",
            "apiKeyEnvVar": "ANTHROPIC_API_KEY",
        },
        "env_template": "# Anthropic Claude\nANTHROPIC_API_KEY=\n",
        "setup_notes": [
            "Generate API key at console.anthropic.com.",
            "Set ANTHROPIC_API_KEY in GitHub Secrets.",
            "Claude has a 200k context window — ideal for large codebase analysis.",
        ],
    },
}


def generate_continue_config_file(registry: dict[str, Any]) -> dict[str, Any]:
    """Generate a complete Continue.dev config.json merging all LLMs."""
    models = []
    for platform_key, config in PLATFORM_CONFIGS.items():
        cc = config.get("continue_config")
        if cc:
            models.append(cc)

    # Also add Gemini and xAI from registry
    for llm in registry.get("toolchain", {}).get("llms", []):
        provider = llm.get("provider", "")
        if provider in ("google", "xai") and llm.get("api_key_ref"):
            models.append({
                "title": llm["name"],
                "provider": "openai",
                "model": llm.get("model", ""),
                "apiBase": llm.get("base_url", "https://api.x.ai/v1") if provider == "xai"
                           else f"https://generativelanguage.googleapis.com/v1beta",
                "apiKeyEnvVar": llm.get("api_key_ref", ""),
            })

    return {
        "$schema": "https://raw.githubusercontent.com/continuedev/continue/main/extensions/vscode/config_schema.json",
        "models": models,
        "tabAutocompleteModel": {
            "title": "GitHub Copilot",
            "provider": "github_copilot",
            "model": "gpt-4o",
        },
        "allowAnonymousTelemetry": False,
        "docs": [],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Multi-Platform Wiring Agent")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    registry = load_registry()
    out_dir = _REPO_ROOT / "dotfiles" / "platform_configs"
    ingest_dir = _REPO_ROOT / "ingest"
    configs_generated: list[str] = []

    for platform_key, config in PLATFORM_CONFIGS.items():
        filename = f"{platform_key}_config.json"
        if not args.dry_run:
            out_dir.mkdir(parents=True, exist_ok=True)
            p = out_dir / filename
            p.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        print(f"  {'[dry-run] ' if args.dry_run else '✓ '}{filename}")
        configs_generated.append(filename)

    # Combined .env.template
    env_lines = ["# All Platform API Keys — copy to .env and fill in values", ""]
    for config in PLATFORM_CONFIGS.values():
        env_lines.append(f"# {config['name']}")
        env_lines.append(config.get("env_template", "").strip())
        env_lines.append("")

    env_path = _REPO_ROOT / "dotfiles" / "platform_configs" / "all_platforms.env.template"
    if not args.dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        env_path.write_text("\n".join(env_lines))
    print(f"  {'[dry-run] ' if args.dry_run else '✓ '}all_platforms.env.template")

    # Continue.dev config
    continue_config = generate_continue_config_file(registry)
    continue_path = _REPO_ROOT / "dotfiles" / "continue_config.json"
    if not args.dry_run:
        continue_path.write_text(json.dumps(continue_config, indent=2) + "\n")
    print(f"  {'[dry-run] ' if args.dry_run else '✓ '}continue_config.json")

    # Setup guide
    guide_lines = [
        "# Platform Setup Guide\n",
        f"Generated: {datetime.now(timezone.utc).isoformat()}\n",
    ]
    for platform_key, config in PLATFORM_CONFIGS.items():
        guide_lines.append(f"\n## {config['name']}")
        for note in config.get("setup_notes", []):
            guide_lines.append(f"- {note}")

    guide_path = _REPO_ROOT / "dotfiles" / "platform_configs" / "SETUP_GUIDE.md"
    if not args.dry_run:
        guide_path.write_text("\n".join(guide_lines) + "\n")
    print(f"  {'[dry-run] ' if args.dry_run else '✓ '}SETUP_GUIDE.md")

    print(f"\n✓ Platform wiring complete. {len(PLATFORM_CONFIGS)} platforms configured.")


if __name__ == "__main__":
    main()
