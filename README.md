# profile-agent-system v2

Privacy-safe omni-agent system for **simultaneous, parallel configuration and wiring** of personal, business, and enterprise GitHub accounts across all coding applications, IDEs, LLMs, data stores, and external platforms.

---

## 🗺 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│  Orchestrator Agent  (.github/workflows/orchestrator.yml)           │
│  Triggers: issue label · workflow_dispatch · nightly schedule       │
└──────────────────────────────┬──────────────────────────────────────┘
                               │ dispatches in DAG order
          ┌────────────────────┼────────────────────────────┐
          ▼                    ▼                            ▼
   [secret-audit]       [account-config]            (all parallel after account-config)
          │                    │
          └────────────────────┼───────────────────────────────────────────┐
                               │                                           │
         ┌─────────────────────┼──────────────┐               ┌───────────┴────────┐
         ▼                     ▼              ▼               ▼                    ▼
    [ide-sync]           [llm-wiring]   [data-store]   [microsoft-wiring]  [google-wiring]
                              │
              ┌───────────────┼───────────────┐
              ▼               ▼               ▼
        [xai-wiring]  [platform-wiring] [readme-generator]
              │
              └──────────────→ [drift-detection] ←─── all parallel jobs
```

---

## 👤 Accounts Covered

| ID | Type | Email | Default IDE | LLMs |
|---|---|---|---|---|
| personal-icloud | personal | rbailey.713@icloud.com | Cursor | Copilot, ChatGPT Pro, Claude, Codex, Grok, Gemini |
| personal-gmail-713 | personal | 713rbailey@gmail.com | VS Code | Gemini Pro, ChatGPT, Copilot |
| business-gmail-connectedai | org | connectedaiventures@gmail.com | Cursor | Gemini, Grok, Claude, Copilot, Manus |
| enterprise-powerconnection | enterprise | rbailey@powerconnection.com | VS Code | M365 Copilot, GPT-4o, Gemini, Grok, Foundry |
| enterprise-connectedenergy | enterprise | rbailey@connectedenergyservices.com | Cursor | Copilot, GPT-4o, Claude, Grok, Gemini |
| xai-powerconnection | enterprise | x@powerconnection.com | Cursor | Grok 4 Personal+Business, Voice, Video, Terminal |

> Edit [`registry/account_registry.json`](registry/account_registry.json) to update usernames and preferences.

---

## 🔌 Platforms Wired

### AI / LLMs
| Platform | Agent | Config |
|---|---|---|
| GitHub Copilot (Individual + Business) | llm-wiring | dotfiles/\*/settings.json |
| ChatGPT Pro + OpenAI API | platform-wiring | dotfiles/platform_configs/openai-chatgpt-pro_config.json |
| OpenAI Codex CLI | llm-wiring | codex-mini-latest |
| Anthropic Claude Sonnet | platform-wiring | dotfiles/platform_configs/anthropic-claude_config.json |
| Google Gemini Pro (×2 accounts) | google-wiring | dotfiles/\*/gemini_\*_config.json |
| xAI Grok 4 (Personal + Business Super Heavy) | xai-wiring | dotfiles/\*/grok_\*_config.json |
| xAI Terminal Coding Agent | xai-wiring | dotfiles/\*/xai_terminal_coding_config.json |
| xAI Voice Agent | xai-wiring | dotfiles/\*/xai_voice_agent_config.json |
| xAI Video & Photo Agent | xai-wiring | dotfiles/\*/xai_video_photo_config.json |
| Manus AI Agent | platform-wiring | dotfiles/platform_configs/manus_config.json |
| Perplexity AI (Web + Computer) | platform-wiring | dotfiles/platform_configs/perplexity_config.json |
| Meta AI (Llama 3.1) | platform-wiring | dotfiles/platform_configs/meta-ai_config.json |

### Microsoft
| Platform | Agent | Config |
|---|---|---|
| Microsoft 365 Copilot Business | microsoft-wiring | dotfiles/\*/microsoft_graph_config.json |
| Microsoft Personal Copilot | microsoft-wiring | |
| Copilot Studio / Azure AI Foundry | microsoft-wiring | dotfiles/\*/copilot_studio_config.json |
| Microsoft Graph API | microsoft-wiring | M365 user, mail, calendar, files |
| Power Apps / Power Platform | microsoft-wiring | dotfiles/\*/powerapps_config.json |

### Google
| Platform | Agent | Config |
|---|---|---|
| Google Workspace (713rbailey + connectedai) | google-wiring | workspace config + merge plan |
| Google Gemini Pro (merged → powerconnection) | google-wiring | gemini_merge_plan.json |
| Google Cloud Platform | google-wiring | google_cloud_config.json |

### Dev / Other
| Platform | Agent | Config |
|---|---|---|
| Replit + AI | platform-wiring | dotfiles/replit/.replit |
| AntiGravity IDE + AI | platform-wiring | dotfiles/antigravity/config.json |
| NetZero Lending.io | platform-wiring | API + DB config |

---

## 📦 Desktop File Ingest Pipeline (150 GB)

Process your desktop dev files into organized GitHub repos:

```bash
# Step 1: Scan locally (requires filesystem access)
python -m ingest.desktop_ingest_pipeline scan \
  --source ~/Desktop/dev_files --output /tmp/ingest

# Step 2: Triage (classify each file)
python -m ingest.desktop_ingest_pipeline triage \
  --manifest /tmp/ingest/manifest.json

# Step 3: Sort to repos (assign by pattern matching)
python -m ingest.desktop_ingest_pipeline sort \
  --manifest /tmp/ingest/manifest.json

# Step 4: Report
python -m ingest.desktop_ingest_pipeline report \
  --manifest /tmp/ingest/manifest.json --output /tmp/ingest
```

**Repo assignment patterns:**
- `netzero/lending` → `netzero-lending` (enterprise-connectedenergy)
- `energy/solar/grid` → `connected-energy-core`
- `ai/llm/agent/grok` → `ai-agent-system` (business-gmail-connectedai)
- `power/connection` → `powerconnection-core`
- `cursor/vscode/dotfile` → `dotfiles` (personal-icloud)
- `antigravity` → `antigravity-projects`
- `replit` → `replit-projects`

---

## 🎙 xAI Voice/Media Batch Uploads

Upload training data for personal voice agents and Grok bots:

```bash
# Voice files (mp3, wav, m4a)
export XAI_API_KEY_BUSINESS="your-key"
./ingest/xai_voice_batch_upload.sh ~/path/to/voice/recordings

# Photos and videos
./ingest/xai_media_batch_upload.sh ~/path/to/photos_videos
```

---

## 🚀 Quick Start

### 1. Fill in your account registry
Edit [`registry/account_registry.json`](registry/account_registry.json) — replace all `REPLACE_WITH_*` values with your actual GitHub usernames.

### 2. Add GitHub Secrets
Follow [`registry/SECRETS_SETUP.md`](registry/SECRETS_SETUP.md) — add each secret to GitHub Settings → Secrets and variables → Actions.

**Minimum to start:** `GH_TOKEN_PERSONAL_ICLOUD` (or your primary account token)

### 3. Trigger a sync
- Open a GitHub Issue → add label `agent:sync-all`
- Or: Actions → Orchestrator Agent → Run workflow → scope: `all`

### 4. Wire a specific platform
- Actions → [Microsoft/Google/xAI/Platform Wiring] → Run workflow

### 5. Process your desktop files
- Run the ingest pipeline locally (see above)
- Then trigger `desktop-ingest.yml` for the triage/sort/report phases

---

## 📁 Repository Structure

```
.
├── registry/
│   ├── account_registry.json       # ← Edit this first
│   ├── account_registry.schema.json
│   ├── swarm_dag.json              # Agent execution DAG
│   └── SECRETS_SETUP.md           # ← Read this second
├── agents/
│   ├── skills/                     # Reusable skill library
│   │   ├── profile_reader.py
│   │   ├── secret_resolver.py     # Never reads secret values
│   │   ├── github_api.py
│   │   ├── ide_config.py
│   │   └── llm_router.py
│   ├── sub_agents/
│   │   ├── account_config_agent.py
│   │   ├── ide_sync_agent.py
│   │   ├── llm_wiring_agent.py
│   │   ├── data_store_agent.py
│   │   ├── secret_audit_agent.py
│   │   ├── readme_generator_agent.py
│   │   ├── microsoft_wiring_agent.py  # M365, Graph, Copilot Studio
│   │   ├── google_wiring_agent.py     # Workspace, Gemini, Cloud
│   │   ├── xai_wiring_agent.py        # Grok, Voice, Video, Terminal
│   │   └── platform_wiring_agent.py   # Manus, Perplexity, Meta, Replit, AntiGravity, NetZero
│   └── swarm/
│       └── controller.py           # DAG execution controller
├── .github/workflows/
│   ├── orchestrator.yml            # Master orchestrator
│   ├── secret-audit.yml
│   ├── account-config.yml
│   ├── ide-sync.yml
│   ├── llm-wiring.yml
│   ├── data-store.yml
│   ├── microsoft-wiring.yml
│   ├── google-wiring.yml
│   ├── xai-wiring.yml
│   ├── platform-wiring.yml
│   ├── readme-generator.yml
│   ├── drift-detection.yml
│   └── desktop-ingest.yml
├── ingest/
│   ├── desktop_ingest_pipeline.py  # 150GB file sorter
│   ├── xai_voice_batch_upload.sh   # Voice training data uploader
│   └── xai_media_batch_upload.sh   # Photos/video uploader
├── dotfiles/
│   ├── vscode/                     # VS Code settings, extensions, keybindings
│   ├── cursor/                     # Cursor settings
│   ├── jetbrains/                  # JetBrains XML
│   ├── replit/                     # .replit config
│   ├── antigravity/                # AntiGravity config
│   ├── continue_config.json        # Continue.dev (all LLMs)
│   └── platform_configs/           # Per-platform JSON configs + SETUP_GUIDE.md
├── profile/
│   ├── schema/profile.schema.json
│   └── generated/                  # Auto-generated per-account READMEs
├── dashboard/
│   └── index.html                  # Status dashboard (GitHub Pages)
├── scripts/
│   ├── generate_readme.py
│   ├── merge_profile.py
│   └── validate_profile.py
└── PROFILE_QUESTIONNAIRE.md
```

---

## 🔐 Security Model

- Secret **values** are never stored — only reference names in the registry
- `secret_resolver.py` checks presence without reading values
- Any account-modifying action opens a GitHub issue/PR for human review first
- Privacy tiers: `public_safe / private / sensitive / never_store_without_confirmation`
- `.gitignore` excludes `.env`, `*.key`, `*.pem`, and similar
