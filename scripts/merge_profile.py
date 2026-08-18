import json
import sys
from pathlib import Path

SOURCE_ORDER = ["user", "copilot_business", "codex", "gemini", "grok", "copilot_personal"]


def load_json(path):
    p = Path(path)
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def deep_merge(base, incoming):
    if isinstance(base, dict) and isinstance(incoming, dict):
        result = dict(base)
        for k, v in incoming.items():
            if k not in result:
                result[k] = v
            else:
                result[k] = deep_merge(result[k], v)
        return result
    if isinstance(base, list) and isinstance(incoming, list):
        seen = set()
        out = []
        for item in base + incoming:
            marker = json.dumps(item, sort_keys=True, default=str)
            if marker not in seen:
                seen.add(marker)
                out.append(item)
        return out
    return incoming if incoming not in [None, "", [], {}] else base


def main():
    if len(sys.argv) != 7:
        print("Usage: merge_profile.py codex.json grok.json gemini.json copilot_personal.json copilot_business.json merged_profile.json")
        sys.exit(1)

    codex, grok, gemini, copilot_personal, copilot_business, out_path = sys.argv[1:]

    sources = {
        "codex": load_json(codex),
        "grok": load_json(grok),
        "gemini": load_json(gemini),
        "copilot_personal": load_json(copilot_personal),
        "copilot_business": load_json(copilot_business),
    }

    merged = {
        "metadata": {
            "schema_version": "1.0.0",
            "updated_at": None,
            "source_priority": SOURCE_ORDER
        },
        "privacy": {
            "public_safe": [],
            "private": [],
            "sensitive": [],
            "never_store_without_confirmation": []
        },
        "profile": {},
        "conflicts": []
    }

    for name in SOURCE_ORDER[1:]:
        merged["profile"] = deep_merge(merged["profile"], sources.get(name, {}))

    merged["profile"] = deep_merge(merged["profile"], sources.get("user", {}))

    Path(out_path).write_text(json.dumps(merged, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
