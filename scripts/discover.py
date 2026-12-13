"""Find openings on public employer boards and rank them against a local resume."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import urlopen

from apply import terms

BOARD_HOSTS = frozenset({
    "linkedin.com", "www.linkedin.com", "in.linkedin.com",
    "indeed.com", "www.indeed.com", "in.indeed.com", "uk.indeed.com",
    "naukri.com", "www.naukri.com", "internshala.com", "www.internshala.com",
    "boards.greenhouse.io", "job-boards.greenhouse.io", "job-boards.eu.greenhouse.io",
    "jobs.lever.co", "jobs.eu.lever.co", "jobs.ashbyhq.com",
})


def allowed_url(url, employer_hosts=()):
    if not url.isascii() or any(
        c.isspace() or ord(c) < 32 or c in '\\<>"|' for c in url
    ):
        return False
    try:
        target = urlsplit(url)
        host = target.hostname or ""
        if host in BOARD_HOSTS:
            if host.endswith("linkedin.com") and not target.path.startswith("/jobs/view/"):
                return False
            if host.endswith("indeed.com") and target.path.rstrip("/") != "/viewjob":
                return False
        return (target.scheme == "https" and target.username is None and target.password is None
                and target.port in (None, 443) and bool(target.path.strip("/"))
                and (host in BOARD_HOSTS or host in employer_hosts))
    except ValueError:
        return False


def clean(html):
    return " ".join(unescape(re.sub(r"<[^>]*>", " ", unescape(html))).split())


def read_resume(path):
    if path.suffix.casefold() == ".txt":
        result = path.read_text(encoding="utf-8-sig")
    elif path.suffix.casefold() == ".pdf":
        from pypdf import PdfReader
        result = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    else:
        raise ValueError("Supply a text-based PDF or UTF-8 text resume")
    if not result.strip():
        raise ValueError("No text found. Export a text-based PDF or supply verified text.")
    return result


def board_jobs(board):
    provider, separator, token = board.partition(":")
    if not separator or not re.fullmatch(r"[\w-]+", token, re.ASCII):
        raise ValueError("Board format is greenhouse:slug, lever:slug or lever-eu:slug")
    if provider == "greenhouse":
        endpoint = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
    elif provider in {"lever", "lever-eu"}:
        domain = "api.eu.lever.co" if provider == "lever-eu" else "api.lever.co"
        endpoint = f"https://{domain}/v0/postings/{token}?mode=json"
    else:
        raise ValueError(f"Unsupported board provider: {provider}")
    with urlopen(endpoint, timeout=12) as response:
        payload = json.load(response)
    if provider == "greenhouse":
        return [dict(id=f"{board}:{job['id']}", title=job["title"],
                     location=job.get("location", {}).get("name", ""),
                     description=clean(job.get("content") or ""),
                     url=job["absolute_url"]) for job in payload["jobs"]]
    return [dict(id=f"{board}:{job['id']}", title=job["text"],
                 location=", ".join(job.get("categories", {}).get("allLocations") or
                                    [job.get("categories", {}).get("location") or ""]),
                 mode=job.get("workplaceType") or "",
                 description=job.get("descriptionPlain") or clean(job.get("description", "")),
                 url=job.get("applyUrl") or job["hostedUrl"]) for job in payload]


def match(phrase, field):
    pattern = r"(?<!\w)" + re.escape(phrase.casefold()) + r"(?!\w)"
    return re.search(pattern, field.casefold()) is not None


def shortlist(jobs, resume, roles, locations, mode, limit, employer_hosts=()):
    # Avoid ranking on contact information, prose filler or repeated words.
    resume_terms = terms(re.sub(r"\S+@\S+|https?://\S+", "", resume))
    seen = set()
    results = []
    for job in jobs:
        if not allowed_url(job["url"], employer_hosts) or job["url"] in seen:
            continue
        if not any(match(role, job["title"]) for role in roles):
            continue
        location = job.get("location") or ""
        workplace = re.sub(r"[\s-]", "", (job.get("mode") or "").casefold())
        if not workplace or workplace == "unspecified":
            hints = [label for label in ("remote", "hybrid", "onsite")
                     if match(label, location)
                     or (label == "onsite" and match("on-site", location))]
            workplace = hints[0] if len(hints) == 1 else ""
        if mode and workplace not in mode:
            continue
        if locations and not any(match(place, location) for place in locations):
            continue
        seen.add(job["url"])
        overlap = sorted(resume_terms & terms(job["title"] + " " + job["description"]))
        results.append(dict(job, reported_mode=job.get("mode"), mode=workplace,
                            score=len(overlap), overlap=overlap))
    return sorted(results, key=lambda job: (-job["score"], job["id"]))[:limit]


def fetch(board):
    try:
        return board_jobs(board), None
    except (URLError, TimeoutError, ValueError, KeyError, TypeError) as err:
        return [], f"{board}: {err}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("resume", type=Path)
    parser.add_argument("--board", action="append", default=[],
                        help="Public employer feed, such as greenhouse:company")
    parser.add_argument("--snapshot", type=Path, help="JSON list of normalized postings")
    parser.add_argument("--employer-host", action="append", default=[],
                        help="Exact hostname independently verified as an official careers site")
    parser.add_argument("--role", action="append", required=True)
    parser.add_argument("--location", action="append", default=[])
    parser.add_argument("--mode", action="append", choices=["remote", "hybrid", "onsite"])
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--out", type=Path, default=Path("shortlist.json"))
    args = parser.parse_args()
    if args.limit < 1 or not (args.board or args.snapshot):
        parser.error("Provide a positive limit and at least one board or snapshot")
    employer_hosts = {host.lower() for host in args.employer_host}
    if any(not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+", host)
           for host in employer_hosts):
        parser.error("Employer hosts must be exact DNS names")
    try:
        resume = read_resume(args.resume)
        jobs = json.loads(args.snapshot.read_text(encoding="utf-8-sig")) if args.snapshot else []
        warnings = []
        with ThreadPoolExecutor(max_workers=6) as pool:
            for items, warning in pool.map(fetch, list(dict.fromkeys(args.board))):
                jobs.extend(items)
                if warning:
                    warnings.append(warning)
        if args.board and len(warnings) == len(set(args.board)) and not args.snapshot:
            parser.error("All requested boards failed: " + "; ".join(warnings))
        matches = shortlist(jobs, resume, args.role, args.location, args.mode, args.limit,
                            employer_hosts)
        args.out.write_text(json.dumps(matches, indent=2, ensure_ascii=False), encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as err:
        parser.error(str(err))
    print(json.dumps({"file": str(args.out), "matches": [
        {key: job[key] for key in ("id", "title", "location", "mode", "url", "score")}
        for job in matches], "warnings": warnings}, ensure_ascii=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
