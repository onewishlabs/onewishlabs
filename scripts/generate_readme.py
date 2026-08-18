import json
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 3:
        print("Usage: generate_readme.py merged_profile.json README.generated.md")
        sys.exit(1)

    profile_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])
    profile = json.loads(profile_path.read_text())

    identity = profile.get("profile", {}).get("professional_identity_and_career", {})
    brand = profile.get("profile", {}).get("brand_public_presence_and_autonomy", {})
    summary = profile.get("profile", {}).get("summary_and_reflection", {}).get("personal_elevator_pitch", "")

    content = f"""# Hi there 👋

{summary or 'Welcome to my profile.'}

## About me
- Role: {identity.get('primary_role')}
- Discipline: {identity.get('professional_discipline')}
- Tagline: {brand.get('professional_tagline')}

## What I work on
- {', '.join(profile.get('profile', {}).get('technical_skills_and_expertise', {}).get('primary_languages', []))}

## More
This profile is generated from a structured questionnaire and normalized agent memory pipeline.
"""
    output_path.write_text(content)


if __name__ == "__main__":
    main()
