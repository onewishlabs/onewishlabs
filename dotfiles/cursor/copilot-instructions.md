# GitHub Copilot Custom Instructions (VS Code)

## Workspace context
This workspace is part of a personal and enterprise GitHub account
synchronisation system built with Python and GitHub Actions.

## Code style preferences
- Python: follow PEP 8; use type hints; prefer dataclasses or typed dicts.
- YAML: 2-space indentation; quote strings containing special characters.
- JSON: 2-space indentation; trailing newlines.
- Markdown: ATX headings; blank lines around headings and blocks.

## Security rules
- Never suggest hardcoding secrets, API keys, tokens, or passwords.
- Always reference secrets by environment variable or GitHub Secrets name.
- Prefer `os.environ.get(ref)` patterns over direct imports of credentials.
- When writing GitHub Actions, always use `${{ secrets.SECRET_NAME }}` syntax.

## Agent system conventions
- Secret reference fields are named `*_ref` and hold env var names, never values.
- Use `agents/skills/secret_resolver.py` for all secret access.
- Sub-agents live in `agents/sub_agents/`; skills in `agents/skills/`.
- State is persisted to `state/swarm_state.json`.

## Preferred patterns
- Explicit error handling over silent failures.
- Clear docstrings on public functions.
- CLI interfaces via `argparse` with `--dry-run` flags.
- Structured JSON output for machine-readable results.
