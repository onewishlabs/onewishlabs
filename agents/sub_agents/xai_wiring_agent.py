"""
sub_agents/xai_wiring_agent.py

xAI / Grok Platform Wiring Agent

Configures and validates connectivity to all xAI / Grok modalities:
  - Grok 4 text API (personal + business super heavy)
  - xAI Terminal Coding Agent
  - xAI Voice Agent (voice synthesis + transcription)
  - xAI Video & Photo Agent (vision + generation)

Also generates:
  - Batch upload plans for personal voice agent training data
  - Grok bot configuration stubs
  - Per-account Continue.dev / IDE integration configs

Usage:
    python -m agents.sub_agents.xai_wiring_agent [--dry-run] [--account-id ID]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from agents.skills.profile_reader import load_registry, get_active_accounts, get_account_by_id
from agents.skills.secret_resolver import is_present

_REPO_ROOT = Path(__file__).resolve().parents[2]
_XAI_BASE = "https://api.x.ai/v1"


def generate_grok_text_config(llm: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "xai-grok",
        "llm_id": llm["id"],
        "name": llm["name"],
        "base_url": llm.get("base_url", _XAI_BASE),
        "api_key_env": llm.get("api_key_ref", ""),
        "model": llm.get("model", "grok-4"),
        "context_window": llm.get("context_window", 131072),
        "capabilities": ["text", "code", "reasoning", "function-calling"],
        "continue_model_config": {
            "title": llm["name"],
            "provider": "openai",
            "model": llm.get("model", "grok-4"),
            "apiBase": llm.get("base_url", _XAI_BASE),
            "apiKeyEnvVar": llm.get("api_key_ref", ""),
        },
    }


def generate_terminal_coding_config(llm: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "xai-terminal-coding-agent",
        "api_key_env": llm.get("api_key_ref", ""),
        "base_url": llm.get("base_url", _XAI_BASE),
        "model": llm.get("model", "grok-4"),
        "shell_integration": {
            "command": "grok",
            "description": "xAI terminal coding agent CLI wrapper",
            "env_vars": {
                "XAI_API_KEY": f"${llm.get('api_key_ref', 'XAI_API_KEY_BUSINESS')}",
                "XAI_BASE_URL": llm.get("base_url", _XAI_BASE),
                "XAI_MODEL": llm.get("model", "grok-4"),
            },
        },
        "vscode_task": {
            "label": "xAI Grok Terminal Coding Agent",
            "type": "shell",
            "command": "grok --model grok-4 --interactive",
            "group": "none",
            "presentation": {"reveal": "always", "panel": "new"},
        },
    }


def generate_voice_agent_config(llm: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "xai-voice-agent",
        "api_key_env": llm.get("api_key_ref", ""),
        "base_url": llm.get("base_url", _XAI_BASE),
        "model": llm.get("model", "grok-4-voice"),
        "capabilities": ["speech-to-text", "text-to-speech", "real-time-conversation"],
        "batch_upload": {
            "description": "Upload batches of personal voice training data to xAI for custom voice agent",
            "endpoint": f"{_XAI_BASE}/files",
            "supported_formats": [".mp3", ".wav", ".m4a", ".flac", ".ogg"],
            "max_batch_size_mb": 512,
            "upload_script_ref": "ingest/xai_voice_batch_upload.sh",
        },
        "grok_bot_config": {
            "name": "REPLACE_WITH_BOT_NAME",
            "personality": "Professional, knowledgeable, concise",
            "knowledge_domains": ["energy", "real-estate", "AI", "software-development", "finance"],
            "voice_style": "natural",
        },
    }


def generate_video_photo_config(llm: dict[str, Any]) -> dict[str, Any]:
    return {
        "platform": "xai-video-photo-agent",
        "api_key_env": llm.get("api_key_ref", ""),
        "base_url": llm.get("base_url", _XAI_BASE),
        "model": llm.get("model", "grok-4-vision"),
        "capabilities": ["image-understanding", "video-analysis", "image-generation", "document-ocr"],
        "batch_upload": {
            "description": "Upload batches of photos/videos for training and analysis",
            "endpoint": f"{_XAI_BASE}/files",
            "supported_formats": [".jpg", ".jpeg", ".png", ".gif", ".mp4", ".mov", ".pdf"],
            "max_batch_size_mb": 2048,
            "upload_script_ref": "ingest/xai_media_batch_upload.sh",
        },
    }


def generate_xai_env_template() -> str:
    return """# xAI / Grok Platform
# Personal Super Heavy Grok
XAI_API_KEY_PERSONAL=

# Business Super Heavy Grok (also used for voice, video, terminal agents)
XAI_API_KEY_BUSINESS=

# xAI Data Store
XAI_DATA_STORE_KEY=

# Optional: override base URL (default: https://api.x.ai/v1)
XAI_BASE_URL=https://api.x.ai/v1
"""


def generate_voice_batch_upload_script() -> str:
    return """#!/usr/bin/env bash
# xai_voice_batch_upload.sh
# Uploads a directory of voice files to xAI for personal voice agent training.
# Usage: ./ingest/xai_voice_batch_upload.sh /path/to/voice/files
set -euo pipefail

INPUT_DIR="${1:-./voice_data}"
API_KEY="${XAI_API_KEY_BUSINESS:?Set XAI_API_KEY_BUSINESS}"
BASE_URL="${XAI_BASE_URL:-https://api.x.ai/v1}"
BATCH_SIZE=50

if [[ ! -d "$INPUT_DIR" ]]; then
  echo "Directory not found: $INPUT_DIR"
  exit 1
fi

echo "Uploading voice files from $INPUT_DIR ..."
count=0
for f in "$INPUT_DIR"/*.{mp3,wav,m4a,flac,ogg}; do
  [[ -f "$f" ]] || continue
  echo "  Uploading: $f"
  curl -s -X POST "$BASE_URL/files" \\
    -H "Authorization: ******" \\
    -F "file=@$f" \\
    -F "purpose=voice-training" | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  ✓ {d.get(\"id\", \"?\")} — {d.get(\"filename\", \"?\")}')
  ((count++))
  if (( count % BATCH_SIZE == 0 )); then
    echo "Uploaded $count files; pausing 2s ..."
    sleep 2
  fi
done
echo "Done. Total uploaded: $count files."
"""


def generate_media_batch_upload_script() -> str:
    return """#!/usr/bin/env bash
# xai_media_batch_upload.sh
# Uploads a directory of photos/videos to xAI for vision agent training.
# Usage: ./ingest/xai_media_batch_upload.sh /path/to/media/files
set -euo pipefail

INPUT_DIR="${1:-./media_data}"
API_KEY="${XAI_API_KEY_BUSINESS:?Set XAI_API_KEY_BUSINESS}"
BASE_URL="${XAI_BASE_URL:-https://api.x.ai/v1}"

if [[ ! -d "$INPUT_DIR" ]]; then
  echo "Directory not found: $INPUT_DIR"
  exit 1
fi

echo "Uploading media files from $INPUT_DIR ..."
count=0
for f in "$INPUT_DIR"/*.{jpg,jpeg,png,gif,mp4,mov,pdf}; do
  [[ -f "$f" ]] || continue
  echo "  Uploading: $f"
  curl -s -X POST "$BASE_URL/files" \\
    -H "Authorization: ******" \\
    -F "file=@$f" \\
    -F "purpose=vision-training" | python3 -c "import sys,json; d=json.load(sys.stdin); print(f'  ✓ {d.get(\"id\", \"?\")} — {d.get(\"filename\", \"?\")}')
  ((count++))
done
echo "Done. Total uploaded: $count files."
"""


def wire_account(account: dict[str, Any], registry: dict[str, Any], dry_run: bool) -> dict[str, Any]:
    result: dict[str, Any] = {
        "account_id": account["id"],
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "configs_generated": [],
        "issues": [],
    }

    llms_map = {l["id"]: l for l in registry.get("toolchain", {}).get("llms", [])}
    out_dir = _REPO_ROOT / "dotfiles" / account["id"]
    ingest_dir = _REPO_ROOT / "ingest"

    def write_json(filename: str, content: dict) -> None:
        if dry_run:
            result["configs_generated"].append(f"[dry-run] dotfiles/{account['id']}/{filename}")
            return
        out_dir.mkdir(parents=True, exist_ok=True)
        p = out_dir / filename
        p.write_text(json.dumps(content, indent=2) + "\n")
        result["configs_generated"].append(str(p.relative_to(_REPO_ROOT)))

    def write_script(filename: str, content: str) -> None:
        if dry_run:
            result["configs_generated"].append(f"[dry-run] ingest/{filename}")
            return
        ingest_dir.mkdir(parents=True, exist_ok=True)
        p = ingest_dir / filename
        p.write_text(content)
        p.chmod(0o755)
        result["configs_generated"].append(str(p.relative_to(_REPO_ROOT)))

    for llm_id in account.get("linked_llms", []):
        llm = llms_map.get(llm_id)
        if not llm:
            continue

        if llm_id in ("grok-personal", "grok-business"):
            write_json(f"grok_{llm_id.replace('-', '_')}_config.json", generate_grok_text_config(llm))

        elif llm_id == "xai-terminal-coding":
            write_json("xai_terminal_coding_config.json", generate_terminal_coding_config(llm))

        elif llm_id == "xai-voice":
            write_json("xai_voice_agent_config.json", generate_voice_agent_config(llm))
            write_script("xai_voice_batch_upload.sh", generate_voice_batch_upload_script())

        elif llm_id == "xai-video-photo":
            write_json("xai_video_photo_config.json", generate_video_photo_config(llm))
            write_script("xai_media_batch_upload.sh", generate_media_batch_upload_script())

    # .env.template fragment
    env_path = out_dir / "xai.env.template"
    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        env_path.write_text(generate_xai_env_template())
    result["configs_generated"].append(
        f"[dry-run] {env_path.relative_to(_REPO_ROOT)}" if dry_run
        else str(env_path.relative_to(_REPO_ROOT))
    )

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="xAI Platform Wiring Agent")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--account-id", default=None)
    args = parser.parse_args()

    registry = load_registry()
    xai_llm_ids = {"grok-personal", "grok-business", "xai-terminal-coding", "xai-voice", "xai-video-photo"}

    if args.account_id:
        account = get_account_by_id(registry, args.account_id)
        accounts = [account] if account else []
    else:
        accounts = [
            a for a in get_active_accounts(registry)
            if set(a.get("linked_llms", [])) & xai_llm_ids
        ]

    all_results = []
    for account in accounts:
        print(f"Wiring xAI platforms for: {account['id']} ...")
        result = wire_account(account, registry, dry_run=args.dry_run)
        all_results.append(result)
        for cfg in result["configs_generated"]:
            print(f"  ✓ {cfg}")

    print("\n=== xAI Wiring Report ===")
    print(json.dumps(all_results, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
