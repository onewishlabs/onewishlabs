# GitHub Secrets Setup Guide

This file lists every secret reference name used across the agent system.
Add each one to your repository at:
**Settings → Secrets and variables → Actions → New repository secret**

---

## GitHub Account Tokens

| Secret Name | Description | Account |
|---|---|---|
| `GH_TOKEN_PERSONAL_ICLOUD` | Personal Access Token for iCloud/Apple ID GitHub account | rbailey.713@icloud.com |
| `GH_SSH_KEY_PERSONAL_ICLOUD` | SSH private key for iCloud GitHub account | rbailey.713@icloud.com |
| `GH_TOKEN_PERSONAL_713` | Personal Access Token for 713rbailey@gmail.com GitHub account | 713rbailey@gmail.com |
| `GH_SSH_KEY_PERSONAL_713` | SSH private key for Gmail 713 GitHub account | 713rbailey@gmail.com |
| `GH_TOKEN_BUSINESS_CONNECTEDAI` | PAT for Connected AI Ventures GitHub | connectedaiventures@gmail.com |
| `GH_SSH_KEY_BUSINESS_CONNECTEDAI` | SSH key for Connected AI Ventures GitHub | connectedaiventures@gmail.com |
| `GH_TOKEN_ENTERPRISE_POWERCONN` | PAT for Power Connection enterprise GitHub | rbailey@powerconnection.com |
| `GH_SSH_KEY_ENTERPRISE_POWERCONN` | SSH key for Power Connection GitHub | rbailey@powerconnection.com |
| `GH_TOKEN_ENTERPRISE_CONNECTEDENERGY` | PAT for Connected Energy Services GitHub | rbailey@connectedenergyservices.com |
| `GH_SSH_KEY_ENTERPRISE_CONNECTEDENERGY` | SSH key for Connected Energy Services GitHub | rbailey@connectedenergyservices.com |
| `GH_TOKEN_XAI_POWERCONN` | PAT for xAI/X Power Connection GitHub | x@powerconnection.com |
| `GH_SSH_KEY_XAI_POWERCONN` | SSH key for xAI/X Power Connection GitHub | x@powerconnection.com |

> **PAT scopes required:** `repo`, `read:user`, `user:email`, `workflow`, `admin:org` (for org accounts)

---

## OpenAI / Codex / ChatGPT Pro

| Secret Name | Description |
|---|---|
| `OPENAI_API_KEY` | OpenAI API key (used for GPT-4o, Codex CLI, ChatGPT Pro) |
| `OPENAI_ORG_ID` | OpenAI organization ID (optional) |

> Get from: platform.openai.com → API Keys

---

## Anthropic Claude

| Secret Name | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key (Claude Sonnet, Haiku) |

> Get from: console.anthropic.com → API Keys

---

## Google / Gemini

| Secret Name | Description |
|---|---|
| `GOOGLE_AI_API_KEY_PERSONAL` | Gemini API key for 713rbailey@gmail.com |
| `GOOGLE_AI_API_KEY_BUSINESS` | Gemini API key for connectedaiventures@gmail.com (→ powerconnection.com) |
| `GOOGLE_CLOUD_API_KEY` | Google Cloud Platform API key |
| `GOOGLE_CLOUD_PROJECT_ID` | Google Cloud project ID (not secret, but stored here for convenience) |
| `GOOGLE_CLOUD_SA_KEY` | Google Cloud service account key JSON (base64 encoded) |
| `GOOGLE_WORKSPACE_SA_KEY_713` | Google Workspace service account key for 713rbailey@gmail.com domain |
| `GOOGLE_WORKSPACE_SA_KEY_CONNECTEDAI` | Google Workspace SA key for connectedaiventures@gmail.com |

> Get Gemini keys from: aistudio.google.com → Get API Key
> Get Cloud SA keys from: console.cloud.google.com → IAM → Service Accounts

---

## xAI / Grok

| Secret Name | Description |
|---|---|
| `XAI_API_KEY_PERSONAL` | xAI API key for personal Grok Super Heavy account |
| `XAI_API_KEY_BUSINESS` | xAI API key for business Grok Super Heavy + voice/video/terminal agents |
| `XAI_DATA_STORE_KEY` | xAI data store key for batch uploads |

> Get from: x.ai/api → API Keys
> Personal = rbailey Grok personal; Business = x@powerconnection.com

---

## Microsoft Azure / M365 / Copilot

| Secret Name | Description |
|---|---|
| `AZURE_AD_TENANT_ID` | Azure Active Directory Tenant ID |
| `AZURE_AD_CLIENT_ID` | Azure AD App Registration Client ID |
| `AZURE_AD_CLIENT_SECRET` | Azure AD App Registration Client Secret |
| `AZURE_OPENAI_API_KEY` | Azure OpenAI Service API key (M365 Copilot Business) |
| `AZURE_AI_FOUNDRY_KEY` | Azure AI Foundry / Copilot Studio API key |
| `MS_COPILOT_PERSONAL_TOKEN_REF` | Microsoft Personal Copilot access token reference |

> Get from: portal.azure.com → App Registrations → your app → Certificates & secrets
> M365 Copilot: admin.microsoft.com → Copilot settings

---

## Manus AI

| Secret Name | Description |
|---|---|
| `MANUS_API_KEY` | Manus AI platform API key |

> Get from: manus.im → Account → API Keys

---

## Perplexity AI

| Secret Name | Description |
|---|---|
| `PERPLEXITY_API_KEY` | Perplexity AI API key (both Web and Computer Use) |

> Get from: perplexity.ai → Settings → API

---

## Meta AI (Llama)

| Secret Name | Description |
|---|---|
| `META_AI_API_KEY` | Meta AI / Llama API key |

> Get from: ai.meta.com → Developer → API access

---

## Replit

| Secret Name | Description |
|---|---|
| `REPLIT_API_KEY` | Replit platform API token |
| `REPLIT_DB_URL` | Replit database URL |

> Get from: replit.com → Account → API tokens

---

## AntiGravity

| Secret Name | Description |
|---|---|
| `ANTIGRAVITY_API_KEY` | AntiGravity IDE/AI API key |

> Get from your AntiGravity account settings.

---

## NetZero Lending.io

| Secret Name | Description |
|---|---|
| `NETZERO_API_KEY` | NetZero Lending.io API key |
| `NETZERO_DB_URL` | NetZero database connection string |

> Get from the NetZero Lending admin portal.

---

## Data Stores

| Secret Name | Description |
|---|---|
| `SUPABASE_URL` | Supabase project URL (includes anon/service key) |
| `DATABASE_URL_LOCAL` | Local Postgres connection string (dev only) |
| `REDIS_URL` | Redis connection string |

---

## Minimum Required for Basic Operation

If you only want the core GitHub sync to work, you need at minimum:

```
GH_TOKEN_PERSONAL_ICLOUD   — or whichever is your primary account
GH_SSH_KEY_PERSONAL_ICLOUD
```

Add more secrets progressively as you wire each platform.

---

## Security Notes

- Never put actual secret values in `account_registry.json` — only the secret **name** (e.g., `GH_TOKEN_PERSONAL_ICLOUD`)
- All secrets are environment-injected at runtime by GitHub Actions
- The `secret_audit_agent` checks for presence without reading values
- Rotate tokens regularly; update the secret in GitHub Settings (no code changes needed)
