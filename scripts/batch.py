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
from verification import fingerprint, hold_reason, original_posting_time

RISK = {
    "upfront-payment": r"\b(?:pay|payment)\b.{0,40}\b(?:fee|deposit)\b",
    "credential-request": r"\b(?:share|send|provide)\b.{0,35}\b(?:otp|password|bank details)\b",
    "off-platform-only": r"\b(?:whatsapp|telegram)\s+only\b",
}

STATUS_LABELS = {
    "draft": "Open · draft ready",
    "manual-email": "Open · apply by email",
    "batch-limit": "Open · outside draft limit",
    "draft-error": "Open · draft unavailable",
    "posting-closed-or-removed": "Closed or removed",
    "risk-review": "Held · possible risk",
    "ineligible": "Eligibility requirement unmet",
    "posting-details-mismatch": "Held · posting details changed",
    "live-review-stale": "Held · live review expired",
    "application-destination-unverified": "Held · destination unverified",
    "live-application-unverified": "Held · application route unverified",
    "original-posting-time-unverified": "Held · original posting time unverified",
    "outside-posting-age-window": "Outside posting age limit",
}


def markdown_report(items):
    def cell(value):
        safe = str(value or "Unconfirmed").replace("<", "&lt;").replace(">", "&gt;")
        safe = re.sub(r"([\\|`\[\]*_])", r"\\\1", safe)
        return " ".join(safe.split())

    open_rows, rolling_rows, held_rows = [], [], []
    for item in items:
        employer_role = cell(f"{item['company']} — {item['title']}"
                             if item.get("company") else item["title"])
        mode = f" · {item['mode']}" if item["mode"] else ""
        location = cell((item["location"] or "") + mode)
        destination = item.get("application_url")
        if not destination:
            status = STATUS_LABELS.get(item["status"], "Held · needs verification")
            held_rows.append(f"- {employer_role} · {location} · {status}.")
            continue
        label = ("Employer email instructions" if item.get("application_method") == "email"
                 else "Apply for this role")
        action = f"[{label}](<{destination}>)"
        if destination != item["url"]:
            action += f" · [Employer posting](<{item['url']}>)"
        if item.get("posted_at"):
            action += f" · Posted {cell(item['posted_at'])}"
        if item.get("rolling"):
            rolling_rows.append(f"| {employer_role} | {location} | {action} |")
        else:
            skills = ", ".join(item["matching_skills"]) or "See the role requirements"
            open_rows.append(f"| {employer_role} | {location} | {cell(skills)} | {action} |")

    lines = ["# Job application shortlist", "", "## Verified open roles", ""]
    if open_rows:
        lines.extend(["| Employer and role | Exact location listed | Why it fits | Direct application |",
                      "| --- | --- | --- | --- |", *open_rows])
    else:
        lines.append("No verified open roles matched the requested criteria.")
    if rolling_rows:
        lines.extend(["", "## Rolling programs accepting applications", "",
                      "| Employer and track | Exact location listed | Direct application |",
                      "| --- | --- | --- |", *rolling_rows])
    if held_rows:
        lines.extend(["", "## Held listings", "", *held_rows])
    return "\n".join(lines) + "\n"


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
    hours = config.get("posted_within_hours")
    if hours is not None and (type(hours) is not int or not 1 <= hours <= 8760):
        raise ValueError("posted_within_hours must be an integer from 1 to 8760")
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
        if config.get("posted_within_hours") is not None:
            raise ValueError("The fictional demo has no live posting timestamps")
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
    requested = set(getattr(args, "prepare_id", []))
    demo = getattr(args, "demo", False)
    with TemporaryDirectory() as tmp:
        posting = Path(tmp) / "posting.txt"
        for job in matches:
            checked = verified.get(job["id"], {})
            flags = [name for name, pattern in RISK.items()
                     if re.search(pattern, job["description"], re.I | re.S)]
            item = {key: job[key] for key in ("id", "title", "url", "location", "mode")}
            item["overlap"] = job["overlap"][:12]
            overlap = set(job["overlap"])
            item["matching_skills"] = [skill for skill, tokens in
                                       zip(candidate["skills"], skill_sets)
                                       if tokens and tokens <= overlap][:6]
            item["flags"] = flags
            item["fingerprint"] = fingerprint(job)
            item["reported_mode"] = job["reported_mode"]
            hold = hold_reason(job, checked, config["employer_hosts"],
                               demo=getattr(args, "demo", False),
                               posted_within_hours=config.get("posted_within_hours"))
            if isinstance(checked, dict) and checked.get("url") == job["url"]:
                item["company"] = checked.get("company")
            if not flags and not hold:
                item["application_url"] = checked["application_url"]
                item["application_method"] = checked.get("application_method", "form")
                item["rolling"] = checked.get("rolling") is True
            if not flags and hold in {None, "outside-posting-age-window"}:
                posted = original_posting_time(checked)
                if posted is not None:
                    item["posted_at"] = posted.isoformat()
            if flags:
                item["status"] = "risk-review"
            elif hold:
                item["status"] = hold
            elif not demo and job["id"] not in requested:
                item["status"] = ("manual-email" if item["application_method"] == "email"
                                  else "ready-for-review")
            elif prepared == config["limit"]:
                item["status"] = "batch-limit"
            else:
                posting.write_text(job["description"], encoding="utf-8")
                try:
                    detail = io.StringIO()
                    with redirect_stdout(detail):
                        prepare(argparse.Namespace(profile=args.profile, posting=posting,
                                                   company=checked["company"], role=job["title"],
                                                   id=checked.get("requisition_id") or job["id"],
                                                   submission=None if demo else dict(
                                                       method=item["application_method"],
                                                       url=item["application_url"],
                                                       posting_url=job["url"],
                                                       recipient=checked.get("recipient"),
                                                   )))
                    item["folder"] = json.loads(detail.getvalue())["folder"]
                    item["status"] = "draft"
                    prepared += 1
                except (OSError, ValueError) as exc:
                    item.update(status="draft-error", reason=str(exc))
            result.append(item)
    report = dict(discovered=len(jobs), matched=len(matches), drafted=prepared,
                  posted_within_hours=config.get("posted_within_hours"),
                  fetch_errors=failed, jobs=result, elapsed_seconds=round(perf_counter()-started, 3),
                  model_calls=0)
    args.out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    markdown = args.out.with_name(args.out.name + ".md")
    markdown.write_text(markdown_report(result), encoding="utf-8")
    print(json.dumps(dict(report=str(args.out), manual_report=str(markdown),
                          discovered=len(jobs), matched=len(matches),
                          drafted=prepared, fetch_errors=len(failed), model_calls=0)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("preferences", type=Path)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--reviewed", type=Path)
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--prepare-id", action="append", default=[],
                        help="Posting ID explicitly approved for drafting; repeat as needed")
    parser.add_argument("--out", type=Path, default=Path("batch-report.json"))
    args = parser.parse_args()
    try:
        batch(args)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
