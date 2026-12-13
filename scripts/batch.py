"""Discover, rank and prepare application drafts in one invocation."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from time import perf_counter

from apply import prepare, terms
from discover import fetch, shortlist
from verification import fingerprint, hold_reason

RISK = {
    "upfront-payment": r"\b(?:pay|payment)\b.{0,40}\b(?:fee|deposit)\b",
    "credential-request": r"\b(?:share|send|provide)\b.{0,35}\b(?:otp|password|bank details)\b",
    "off-platform-only": r"\b(?:whatsapp|telegram)\s+only\b",
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def preferences(path):
    config = load(path)
    for key in ("roles", "locations", "modes", "boards", "employer_hosts"):
        values = config.setdefault(key, [])
        if not isinstance(values, list) or any(
            not isinstance(value, str) or not value.strip() for value in values
        ):
            raise ValueError(f"{key} must be a list of nonempty strings")
    config["limit"] = config.get("limit", 10)
    if not config["roles"] or type(config["limit"]) is not int or config["limit"] < 1:
        raise ValueError("Supply at least one role and a positive integer limit")
    if set(config["modes"]) - {"remote", "hybrid", "onsite"}:
        raise ValueError("Modes are remote, hybrid and onsite")
    config["employer_hosts"] = [value.lower() for value in config["employer_hosts"]]
    if any(not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", value)
           for value in config["employer_hosts"]):
        raise ValueError("Employer hosts must be exact DNS names")
    return config


def batch(args):
    started = perf_counter()
    config = preferences(args.preferences)
    candidate = load(args.profile)
    verified = load(args.reviewed) if args.reviewed else {}
    if getattr(args, "demo", False):
        examples = Path(__file__).resolve().parents[1] / "examples"
        if (config["boards"] or args.snapshot is None or args.reviewed is None
                or args.snapshot.resolve() != examples / "jobs.json"
                or args.reviewed.resolve() != examples / "reviewed.json"):
            raise ValueError("--demo is limited to the bundled fictional snapshot and review")
    jobs = load(args.snapshot) if args.snapshot else []
    if not config["boards"] and not args.snapshot:
        raise ValueError("Configure public boards or supply a snapshot")
    failed = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        for found, error in pool.map(fetch, dict.fromkeys(config["boards"])):
            jobs.extend(found)
            if error:
                failed.append(error)
    evidence = [*candidate["skills"], *(bullet for kind in ("experience", "projects")
                for item in candidate.get(kind, []) for bullet in item["bullets"])]
    # Match against evidence without putting contact information into scores.
    matches = shortlist(jobs, "\n".join(evidence), config["roles"], config["locations"],
                        config["modes"], len(jobs), config["employer_hosts"])
    # Rare candidate terms distinguish otherwise similar jobs in this batch.
    frequency = {}
    for job in matches:
        for term in job["overlap"]:
            frequency[term] = frequency.get(term, 0) + 1
    skill_sets = [terms(skill) for skill in candidate["skills"]]
    for job in matches:
        overlap = set(job["overlap"])
        job["rank"] = sum(1 / frequency[word] for word in overlap)
        job["rank"] += sum(2 for skill in skill_sets if skill and skill <= overlap)
    matches.sort(key=lambda item: (-item["rank"], item["id"]))
    result = []
    prepared = 0
    with TemporaryDirectory() as tmp:
        posting = Path(tmp) / "posting.txt"
        for job in matches:
            checked = verified.get(job["id"], {})
            flags = [name for name, pattern in RISK.items()
                     if re.search(pattern, job["description"], re.I | re.S)]
            item = {key: job[key] for key in ("id", "title", "url", "location", "mode")}
            item["overlap"] = job["overlap"][:12]
            item["flags"] = flags
            item["fingerprint"] = fingerprint(job)
            item["reported_mode"] = job["reported_mode"]
            hold = hold_reason(job, checked, config["employer_hosts"],
                               demo=getattr(args, "demo", False))
            if flags:
                item["status"] = "risk-review"
            elif hold:
                item["status"] = hold
            elif prepared == config["limit"]:
                item["status"] = "batch-limit"
            else:
                posting.write_text(job["description"], encoding="utf-8")
                try:
                    detail = io.StringIO()
                    with redirect_stdout(detail):
                        prepare(argparse.Namespace(profile=args.profile, posting=posting,
                                                   company=checked["company"], role=job["title"],
                                                   id=checked.get("requisition_id") or job["id"]))
                    item["folder"] = json.loads(detail.getvalue())["folder"]
                    item["status"] = "draft"
                    prepared += 1
                except (OSError, ValueError) as exc:
                    item.update(status="draft-error", reason=str(exc))
            result.append(item)
    report = dict(discovered=len(jobs), matched=len(matches), drafted=prepared,
                  fetch_errors=failed, jobs=result, elapsed_seconds=round(perf_counter()-started, 3),
                  model_calls=0)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(dict(report=str(args.out), discovered=len(jobs), matched=len(matches),
                          drafted=prepared, fetch_errors=len(failed), model_calls=0)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("preferences", type=Path)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--reviewed", type=Path)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--out", type=Path, default=Path("batch-report.json"))
    args = parser.parse_args()
    try:
        batch(args)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
