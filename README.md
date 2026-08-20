# profile-agent-system

Privacy-safe omni-agent questionnaire, profile extraction system, and **GitHub Account & Toolchain Synchronization Agent System** for multi-domain memory, personalization, and autonomy.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Layer 2 — Orchestrator Agent (.github/workflows/orchestrator.yml)  │
│  Triggered by: issue label · workflow_dispatch · nightly cron       │
└──────────────────────┬──────────────────────────────────────┘
                       │ dispatches
     ┌─────────────────┼─────────────────────────┐
     ▼                 ▼                         ▼
┌──────────┐  ┌──────────────┐  ┌────────────────────────────┐
│ 3a       │  │  3b ide-sync │  │  3c llm-wiring             │
│ account  │  │              │  │                            │
│ config   │  │  3d data-    │  │  3e secret-audit           │
│          │  │  store       │  │                            │
│  3f      │  └──────────────┘  │  Layer 4: Swarm Controller │
│  readme  │                    └────────────────────────────┘
└──────────┘
     │
     ▼
Layer 1: Profile Schema + Account Registry (source of truth)
Layer 5: Dashboard + Drift Detection
```

## Quick Start

### 1. Configure your accounts
Edit [`registry/account_registry.json`](registry/account_registry.json):
- Set your `username`, `type`, `token_ref`, `ssh_key_ref`
- Add linked IDEs, LLMs, and data stores

### 2. Add GitHub Secrets
Add the secret names listed in your registry as actual GitHub Actions secrets
(Settings → Secrets → Actions). Never put real values in the registry.

### 3. Trigger a full sync
- Open a GitHub issue and add the label `agent:sync-all`, **or**
- Go to Actions → Orchestrator Agent → Run workflow

### 4. Fill out your profile questionnaire
Fill [`PROFILE_QUESTIONNAIRE.md`](PROFILE_QUESTIONNAIRE.md) and run the merge scripts.

---

## Repository Structure

```
.
├── registry/
│   ├── account_registry.json       # Your accounts, IDEs, LLMs, data stores
│   └── account_registry.schema.json
├── agents/
│   ├── skills/                     # Reusable Python skill library
│   │   ├── profile_reader.py       # Load registry + merged profile
│   │   ├── secret_resolver.py      # Secret presence check (never reads values)
│   │   ├── github_api.py           # GitHub REST/GraphQL wrapper
│   │   ├── ide_config.py           # VS Code / Cursor / JetBrains config helpers
│   │   └── llm_router.py           # LLM endpoint mapping + .env.template builder
│   ├── sub_agents/
│   │   ├── account_config_agent.py # 3a: Check + configure GitHub accounts
│   │   ├── ide_sync_agent.py       # 3b: Sync IDE configurations
│   │   ├── llm_wiring_agent.py     # 3c: Wire LLM endpoints
│   │   ├── data_store_agent.py     # 3d: Verify data store connectivity
│   │   ├── secret_audit_agent.py   # 3e: Audit required secrets
│   │   └── readme_generator_agent.py # 3f: Generate profile READMEs
│   └── swarm/
│       └── controller.py           # DAG-based swarm execution controller
├── .github/workflows/
│   ├── orchestrator.yml            # Top-level orchestrator
│   ├── account-config.yml
│   ├── ide-sync.yml
│   ├── llm-wiring.yml
│   ├── data-store.yml
│   ├── secret-audit.yml
│   ├── readme-generator.yml
│   └── drift-detection.yml
├── dotfiles/
│   ├── vscode/                     # VS Code canonical settings
│   ├── cursor/                     # Cursor AI settings
│   └── jetbrains/                  # JetBrains shared settings
├── dashboard/
│   └── index.html                  # Status dashboard (GitHub Pages)
├── profile/
│   ├── schema/profile.schema.json  # Privacy-tiered profile schema
│   └── generated/                  # Auto-generated per-account READMEs
├── scripts/
│   ├── generate_readme.py
│   ├── merge_profile.py
│   └── validate_profile.py
└── PROFILE_QUESTIONNAIRE.md
```

## Security Model

- **Secret refs only**: the registry stores the *name* of a GitHub Secret, never its value.
- **Approval gate**: any agent action that modifies account settings opens an issue/PR for human review first.
- **Secret audit**: the `secret_audit_agent` verifies presence without reading values.
- **Privacy tiers**: profile fields use `public_safe / private / sensitive / never_store_without_confirmation`.

## Profile Extraction Flow

1. Fill out the questionnaire
2. Run extraction prompts for each LLM
3. Normalize into JSON outputs
4. Merge and resolve conflicts: `python scripts/merge_profile.py ...`
5. Generate public-facing profile content: `python scripts/generate_readme.py ...`
6. Run `readme_generator_agent` to push per-account READMEs
