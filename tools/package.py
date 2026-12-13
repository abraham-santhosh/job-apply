"""Build the Claude skill and ChatGPT plugin from the same portable source."""
import argparse
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = "https://github.com/abraham-santhosh/job-apply"
AUTHOR = "Job Apply contributors"
LOGO = "assets/job-apply-logo.png"
DOCUMENTS = ("SKILL.md", "CHAT-PROMPT.md", "REPORT-FORMAT.md", "README.md",
             "LICENSE", "requirements.txt")
FIXTURES = ("backend.txt", "frontend.txt", "candidate.json", "jobs.json",
            "preferences.json", "reviewed.json")
SCRIPTS = ("apply.py", "autofill.mjs", "batch.py", "benchmark.py", "discover.py",
           "submission.py", "tracker.py", "verification.py")


def package(output, version):
    output.mkdir(parents=True, exist_ok=True)
    entries = (*DOCUMENTS, *(f"examples/{name}" for name in FIXTURES),
               *(f"scripts/{name}" for name in SCRIPTS))
    manifest = {
        "name": "job-apply",
        "version": version,
        "description": "Find verified jobs, prepare approved drafts, and track authorized applications.",
        "author": {"name": AUTHOR, "url": REPOSITORY},
        "homepage": REPOSITORY,
        "repository": REPOSITORY,
        "license": "MIT",
    }
    interface = {
        "displayName": "Job Apply",
        "shortDescription": "Find jobs and tailor resumes",
        "longDescription": (
            "Confirm your search preferences, shortlist verified job openings with direct "
            "application links, and prepare tailored resumes for roles you approve."
        ),
        "developerName": AUTHOR,
        "category": "Productivity",
        "capabilities": ["Read", "Write"],
        "websiteURL": REPOSITORY,
        "logo": f"./{LOGO}",
    }
    for filename, prefix, plugin in [
        ("job-apply-skill.zip", "job-apply/", False),
        ("job-apply-plugin.zip", "skills/job-apply/", True),
    ]:
        path = output / filename
        with ZipFile(path, "w", ZIP_DEFLATED) as archive:
            if plugin:
                portable = dict(manifest, extensions={"com.openai": {"interface": interface}})
                archive.writestr("plugin.json", json.dumps(portable, indent=2))
                archive.writestr(".codex-plugin/plugin.json",
                                 json.dumps(dict(manifest, skills="./skills/",
                                                 interface=interface), indent=2))
                archive.write(ROOT / LOGO, LOGO)
            for name in entries:
                archive.write(ROOT / name, prefix + name)
        print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    package(args.out, args.version)
