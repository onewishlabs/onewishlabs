"""
ingest/desktop_ingest_pipeline.py

Desktop File Ingest Pipeline

Processes the ~150GB of dev files from a local desktop directory:
  1. SCAN    — Walk the directory tree and build a manifest
  2. CLASSIFY — Categorise each file by type, language, project, framework
  3. DEDUPLICATE — Detect duplicate files by content hash
  4. TRIAGE  — Assign each file to: keep / refactor / archive / delete
  5. SORT    — Generate a target directory structure mapped to GitHub repos
  6. MERGE   — Produce per-repo bundles ready to push to GitHub accounts
  7. REPORT  — Output a full JSON report + Markdown summary

This script runs LOCALLY (not in CI) because it needs access to the desktop.
It never uploads data automatically — all uploads require explicit confirmation.

Usage:
    python -m ingest.desktop_ingest_pipeline scan   --source ~/Desktop/dev_files --output /tmp/ingest
    python -m ingest.desktop_ingest_pipeline triage  --manifest /tmp/ingest/manifest.json
    python -m ingest.desktop_ingest_pipeline sort    --manifest /tmp/ingest/manifest.json --registry registry/account_registry.json
    python -m ingest.desktop_ingest_pipeline report  --manifest /tmp/ingest/manifest.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]

# ── File type classification ────────────────────────────────────────────────

LANGUAGE_MAP: dict[str, str] = {
    ".py": "python", ".pyi": "python",
    ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript",
    ".jsx": "javascript",
    ".go": "go",
    ".rs": "rust",
    ".java": "java", ".kt": "kotlin",
    ".cs": "csharp",
    ".cpp": "cpp", ".cc": "cpp", ".c": "c", ".h": "c",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".html": "html", ".htm": "html",
    ".css": "css", ".scss": "scss", ".sass": "scss",
    ".sql": "sql",
    ".sh": "shell", ".bash": "shell", ".zsh": "shell",
    ".ps1": "powershell",
    ".yaml": "yaml", ".yml": "yaml",
    ".json": "json",
    ".toml": "toml",
    ".md": "markdown", ".mdx": "markdown",
    ".ipynb": "jupyter",
    ".r": "r", ".R": "r",
    ".tf": "terraform", ".tfvars": "terraform",
    ".Dockerfile": "docker", "Dockerfile": "docker",
    ".xml": "xml",
    ".env": "config", ".env.example": "config", ".env.template": "config",
}

FRAMEWORK_SIGNALS: dict[str, list[str]] = {
    "nextjs": ["next.config.js", "next.config.ts", ".next/"],
    "react": ["react", "jsx", "tsx", "create-react-app"],
    "vue": ["vue.config.js", ".vue"],
    "django": ["manage.py", "settings.py", "wsgi.py"],
    "fastapi": ["fastapi", "uvicorn"],
    "flask": ["flask", "app.py"],
    "express": ["express", "app.js", "server.js"],
    "supabase": ["supabase", "@supabase"],
    "prisma": ["schema.prisma", "prisma/"],
    "tailwind": ["tailwind.config.js", "tailwindcss"],
    "github-actions": [".github/workflows"],
    "docker": ["Dockerfile", "docker-compose"],
    "terraform": [".tf", "main.tf"],
}

REPO_ASSIGNMENT_RULES: list[dict[str, Any]] = [
    {"pattern": ["netzero", "lending", "loan"], "repo": "netzero-lending", "account": "enterprise-connectedenergy"},
    {"pattern": ["energy", "solar", "grid", "utility"], "repo": "connected-energy-core", "account": "enterprise-connectedenergy"},
    {"pattern": ["ai", "llm", "agent", "grok", "gemini", "copilot", "openai"], "repo": "ai-agent-system", "account": "business-gmail-connectedai"},
    {"pattern": ["github", "workflow", "action", "ci", "cd"], "repo": "onewishlabs", "account": "personal-icloud"},
    {"pattern": ["power", "connection", "powerconnection"], "repo": "powerconnection-core", "account": "enterprise-powerconnection"},
    {"pattern": ["cursor", "vscode", "dotfile", "config"], "repo": "dotfiles", "account": "personal-icloud"},
    {"pattern": ["antigravity", "anti-gravity"], "repo": "antigravity-projects", "account": "personal-icloud"},
    {"pattern": ["replit"], "repo": "replit-projects", "account": "personal-gmail-713"},
]

IGNORE_PATTERNS: set[str] = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    ".DS_Store", "Thumbs.db", "*.pyc", "*.pyo", "*.egg-info",
    "dist", "build", ".next", ".nuxt", "coverage",
}

MAX_FILE_SIZE_MB = 100  # Skip files larger than this


# ── Core pipeline steps ──────────────────────────────────────────────────────

def scan(source_dir: Path, output_dir: Path) -> dict[str, Any]:
    """Walk source_dir and build a complete file manifest."""
    output_dir.mkdir(parents=True, exist_ok=True)
    source_dir = source_dir.expanduser().resolve()
    print(f"Scanning: {source_dir}")

    manifest: dict[str, Any] = {
        "scanned_at": datetime.now(timezone.utc).isoformat(),
        "source_dir": str(source_dir),
        "total_files": 0,
        "total_size_bytes": 0,
        "files": [],
        "skipped": [],
    }

    for root, dirs, files in os.walk(source_dir):
        # Prune ignored directories in-place
        dirs[:] = [d for d in dirs if d not in IGNORE_PATTERNS]
        rel_root = Path(root).relative_to(source_dir)

        for fname in files:
            fpath = Path(root) / fname
            rel_path = rel_root / fname
            suffix = fpath.suffix.lower()

            try:
                stat = fpath.stat()
                size_mb = stat.st_size / (1024 * 1024)

                if size_mb > MAX_FILE_SIZE_MB:
                    manifest["skipped"].append({
                        "path": str(rel_path),
                        "reason": f"File too large ({size_mb:.1f} MB)",
                    })
                    continue

                lang = LANGUAGE_MAP.get(suffix) or LANGUAGE_MAP.get(fname, "other")
                content_hash = _hash_file(fpath) if size_mb < 10 else None

                entry: dict[str, Any] = {
                    "path": str(rel_path),
                    "name": fname,
                    "extension": suffix,
                    "language": lang,
                    "size_bytes": stat.st_size,
                    "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                    "content_hash": content_hash,
                    "framework_hints": _detect_framework(fpath, fname),
                    "triage": None,
                    "assigned_repo": None,
                    "assigned_account": None,
                }
                manifest["files"].append(entry)
                manifest["total_files"] += 1
                manifest["total_size_bytes"] += stat.st_size

            except (PermissionError, OSError) as exc:
                manifest["skipped"].append({"path": str(rel_path), "reason": str(exc)})

    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    size_gb = manifest["total_size_bytes"] / (1024 ** 3)
    print(f"✓ Scanned {manifest['total_files']:,} files ({size_gb:.2f} GB)")
    print(f"  Skipped: {len(manifest['skipped'])}")
    print(f"  Manifest written to: {manifest_path}")
    return manifest


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _detect_framework(fpath: Path, fname: str) -> list[str]:
    detected: list[str] = []
    path_str = str(fpath).lower()
    for framework, signals in FRAMEWORK_SIGNALS.items():
        if any(s.lower() in path_str or s.lower() == fname.lower() for s in signals):
            detected.append(framework)
    return detected


def triage(manifest: dict[str, Any]) -> dict[str, Any]:
    """Assign triage decision to each file: keep | refactor | archive | delete."""
    keep_exts = {e for e, l in LANGUAGE_MAP.items() if l not in ("config",)}
    archive_exts = {".zip", ".tar", ".gz", ".bz2", ".7z", ".rar"}
    delete_exts = {".pyc", ".pyo", ".log", ".tmp", ".bak", ".swp"}

    # Detect duplicates by hash
    hash_counts: dict[str, int] = defaultdict(int)
    for f in manifest["files"]:
        if f.get("content_hash"):
            hash_counts[f["content_hash"]] += 1

    for f in manifest["files"]:
        if f.get("triage"):
            continue
        ext = f.get("extension", "")
        h = f.get("content_hash")

        if ext in delete_exts:
            f["triage"] = "delete"
        elif ext in archive_exts:
            f["triage"] = "archive"
        elif h and hash_counts.get(h, 0) > 1:
            f["triage"] = "duplicate"
        elif f.get("language") in ("python", "typescript", "javascript", "go", "rust"):
            f["triage"] = "keep"
        elif f.get("language") in ("markdown", "yaml", "json", "config"):
            f["triage"] = "keep"
        else:
            f["triage"] = "review"

    counts = defaultdict(int)
    for f in manifest["files"]:
        counts[f.get("triage", "unknown")] += 1
    print("Triage summary:")
    for k, v in sorted(counts.items()):
        print(f"  {k}: {v:,} files")
    return manifest


def sort_to_repos(manifest: dict[str, Any]) -> dict[str, Any]:
    """Assign each file to a GitHub repo + account based on rules."""
    for f in manifest["files"]:
        if f.get("triage") in ("delete", "duplicate"):
            continue
        path_lower = f["path"].lower()
        assigned = False
        for rule in REPO_ASSIGNMENT_RULES:
            if any(p in path_lower for p in rule["pattern"]):
                f["assigned_repo"] = rule["repo"]
                f["assigned_account"] = rule["account"]
                assigned = True
                break
        if not assigned:
            lang = f.get("language", "other")
            f["assigned_repo"] = f"misc-{lang}"
            f["assigned_account"] = "personal-icloud"

    # Build repo summary
    repos: dict[str, dict[str, Any]] = defaultdict(lambda: {"files": 0, "size_bytes": 0, "languages": set()})
    for f in manifest["files"]:
        repo = f.get("assigned_repo") or "unassigned"
        repos[repo]["files"] += 1
        repos[repo]["size_bytes"] += f.get("size_bytes", 0)
        lang = f.get("language")
        if lang:
            repos[repo]["languages"].add(lang)

    manifest["repo_summary"] = {
        repo: {
            "files": data["files"],
            "size_mb": round(data["size_bytes"] / (1024 * 1024), 2),
            "languages": sorted(data["languages"]),
        }
        for repo, data in repos.items()
    }
    print("Repo assignment summary:")
    for repo, data in sorted(manifest["repo_summary"].items(), key=lambda x: -x[1]["files"]):
        print(f"  {repo}: {data['files']:,} files ({data['size_mb']:.1f} MB) [{', '.join(data['languages'][:5])}]")
    return manifest


def report(manifest: dict[str, Any], output_dir: Path) -> None:
    """Write a comprehensive Markdown report."""
    output_dir.mkdir(parents=True, exist_ok=True)
    total_files = manifest["total_files"]
    total_gb = manifest["total_size_bytes"] / (1024 ** 3)

    lines = [
        "# Desktop Dev Files Ingest Report",
        "",
        f"**Scanned at:** {manifest.get('scanned_at', 'N/A')}",
        f"**Source:** `{manifest.get('source_dir', 'N/A')}`",
        f"**Total files:** {total_files:,}",
        f"**Total size:** {total_gb:.2f} GB",
        f"**Skipped:** {len(manifest.get('skipped', []))}",
        "",
        "## Triage Summary",
        "",
    ]

    counts: dict[str, int] = defaultdict(int)
    for f in manifest["files"]:
        counts[f.get("triage", "unknown")] += 1
    for k, v in sorted(counts.items()):
        lines.append(f"- **{k}**: {v:,} files")

    lines += ["", "## Repo Assignment Summary", ""]
    for repo, data in sorted(
        manifest.get("repo_summary", {}).items(),
        key=lambda x: -x[1]["files"]
    ):
        lines.append(
            f"- **{repo}**: {data['files']:,} files, {data['size_mb']:.1f} MB "
            f"| languages: {', '.join(data['languages'][:5]) or 'N/A'}"
        )

    lines += [
        "",
        "## Next Steps",
        "",
        "1. Review `triage: review` files manually.",
        "2. Run `sort` phase to confirm repo assignments.",
        "3. For each repo, create a branch and commit the assigned files.",
        "4. Push to the appropriate GitHub account using `account_config_agent`.",
        "5. Run `refactor_agent` on Python/JS/TS files marked `refactor`.",
        "6. Upload xAI voice/media data using `ingest/xai_voice_batch_upload.sh`.",
    ]

    report_path = output_dir / "INGEST_REPORT.md"
    report_path.write_text("\n".join(lines) + "\n")
    print(f"✓ Report written to: {report_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Desktop File Ingest Pipeline")
    sub = parser.add_subparsers(dest="command")

    scan_p = sub.add_parser("scan", help="Scan source directory and build manifest")
    scan_p.add_argument("--source", required=True)
    scan_p.add_argument("--output", default="/tmp/ingest")

    triage_p = sub.add_parser("triage", help="Assign triage decisions to manifest entries")
    triage_p.add_argument("--manifest", required=True)

    sort_p = sub.add_parser("sort", help="Assign files to GitHub repos")
    sort_p.add_argument("--manifest", required=True)

    report_p = sub.add_parser("report", help="Generate Markdown report from manifest")
    report_p.add_argument("--manifest", required=True)
    report_p.add_argument("--output", default="/tmp/ingest")

    args = parser.parse_args()

    if args.command == "scan":
        scan(Path(args.source), Path(args.output))

    elif args.command == "triage":
        manifest_path = Path(args.manifest)
        manifest = json.loads(manifest_path.read_text())
        manifest = triage(manifest)
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
        print(f"✓ Manifest updated: {manifest_path}")

    elif args.command == "sort":
        manifest_path = Path(args.manifest)
        manifest = json.loads(manifest_path.read_text())
        manifest = sort_to_repos(manifest)
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
        print(f"✓ Manifest updated: {manifest_path}")

    elif args.command == "report":
        manifest = json.loads(Path(args.manifest).read_text())
        report(manifest, Path(args.output))

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
