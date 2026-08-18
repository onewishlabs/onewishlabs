import json
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 2:
        print("Usage: validate_profile.py profile.schema.json")
        sys.exit(1)

    schema_path = Path(sys.argv[1])
    data = json.loads(schema_path.read_text())
    if "$schema" not in data:
        print("Schema missing $schema")
        sys.exit(1)
    print("Schema looks valid.")


if __name__ == "__main__":
    main()
