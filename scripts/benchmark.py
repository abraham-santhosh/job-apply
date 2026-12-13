"""Benchmark fictional batches in a temporary private workspace."""
from argparse import Namespace
from datetime import datetime, timezone
from contextlib import redirect_stdout
import os
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from batch import batch, load
from verification import fingerprint

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def run(count):
    template = load(EXAMPLES / "jobs.json")[0]
    approved = load(EXAMPLES / "reviewed.json")[template["id"]]
    jobs = [dict(template, id=f"bench:{i}",
                 url=f"https://jobs.lever.co/example-labs/{i}") for i in range(count)]
    prefs = dict(load(EXAMPLES / "preferences.json"), limit=count)
    now = datetime.now(timezone.utc).isoformat()
    review = {job["id"]: dict(approved, url=job["url"], application_url=job["url"],
                              checked_at=now, fingerprint=fingerprint(job)) for job in jobs}
    with TemporaryDirectory() as directory:
        return run_in_directory(directory, count, jobs, prefs, review)


def run_in_directory(directory, count, jobs, prefs, review):
    previous = Path.cwd()
    os.chdir(directory)
    try:
        for name, data in [("jobs", jobs), ("preferences", prefs), ("reviewed", review)]:
            Path(name + ".json").write_text(json.dumps(data), encoding="utf-8")
        with redirect_stdout(io.StringIO()):
            batch(Namespace(profile=EXAMPLES / "candidate.json", preferences="preferences.json",
                            snapshot="jobs.json", reviewed="reviewed.json",
                            out=Path("report.json"), prepare_id=[job["id"] for job in jobs]))
        report = load("report.json")
        if report["drafted"] != count:
            raise RuntimeError(f"Expected {count} drafts, got {report['drafted']}")
        return {name: report[name] for name in ("drafted", "elapsed_seconds", "model_calls")}
    finally:
        os.chdir(previous)


if __name__ == "__main__":
    print(json.dumps([run(count) for count in (1, 5, 10, 20)]))
