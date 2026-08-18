# profile-agent-system

Privacy-safe omni-agent questionnaire and profile extraction system for multi-domain memory, personalization, and autonomy.

## Contents
- `PROFILE_QUESTIONNAIRE.md`
- `profile/schema/profile.schema.json`
- `profile/prompts/`
- `scripts/`
- `.github/workflows/profile-extract.yml`

## Goals
- Normalize user profile data into a structured schema
- Separate public-safe, private, sensitive, and confirmation-only fields
- Support cross-model extraction and merge workflows
- Generate a GitHub profile README from merged outputs

## Recommended flow
1. Fill out the questionnaire
2. Run extraction prompts for each model
3. Normalize into JSON outputs
4. Merge and resolve conflicts deterministically
5. Generate public-facing profile content
