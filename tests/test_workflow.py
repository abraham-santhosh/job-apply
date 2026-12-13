import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from datetime import datetime, timezone

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.cwd = Path(temp.name)

    def cli(self, *args, success=True):
        result = subprocess.run([sys.executable, ROOT / "scripts/apply.py", *args],
                                cwd=self.cwd, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result.stdout

    def test_chatgpt_upload_manifest_includes_interface(self):
        subprocess.run([sys.executable, ROOT / "tools/package.py", "--out", self.cwd,
                        "--version", "0.3.4"], check=True, capture_output=True)
        with ZipFile(self.cwd / "job-apply-plugin.zip") as plugin:
            legacy = json.loads(plugin.read(".codex-plugin/plugin.json"))
            portable = json.loads(plugin.read("plugin.json"))
            interface = legacy["interface"]
            self.assertTrue(legacy["author"]["name"].strip())
            self.assertTrue(legacy["author"]["url"].startswith("https://"))
            self.assertEqual(legacy["author"], portable["author"])
            for key in ("displayName", "shortDescription", "longDescription",
                        "developerName", "category"):
                self.assertIsInstance(interface[key], str)
                self.assertTrue(interface[key].strip())
            self.assertLessEqual(len(interface["shortDescription"]), 30)
            self.assertEqual(interface["capabilities"], ["Read", "Write"])
            self.assertEqual(interface, portable["extensions"]["com.openai"]["interface"])
            self.assertEqual(interface["logo"], "./assets/job-apply-logo.png")
            self.assertEqual(plugin.read(interface["logo"][2:]),
                             (ROOT / "assets/job-apply-logo.png").read_bytes())
            self.assertIn("skills/job-apply/SKILL.md", plugin.namelist())
            self.assertNotIn("skills/job-apply/examples/backend.txt", plugin.namelist())
            self.assertNotIn("skills/job-apply/scripts/benchmark.py", plugin.namelist())

    def prepare(self, track, **kwargs):
        return self.cli("prepare", EXAMPLES / "candidate.json", EXAMPLES / (track + ".txt"),
                        "--company", "Example", "--role", track, "--id", track, **kwargs)

    def test_tailoring(self):
        for track, first in [("frontend", "Campus Calendar"), ("backend", "Stock Check")]:
            summary = json.loads(self.prepare(track))
            self.assertEqual(summary["projects"][0], first)
            folder = self.cwd / summary["folder"]
            resume = PdfReader(folder / "resume.pdf")
            self.assertEqual(len(resume.pages), 1)
            text = resume.pages[0].extract_text()
            self.assertIn(first, text)
            self.assertNotIn("Docker", text)
            self.assertIn(summary["evidence"].lower(), (folder / "email.txt").read_text().lower())

    def test_retry_guard(self):
        folder = json.loads(self.prepare("frontend"))["folder"]
        self.prepare("frontend", success=False)
        self.cli("confirm", folder, "mock", success=False)
        self.cli("begin", folder)
        self.cli("begin", folder, success=False)
        self.cli("confirm", folder, "mock")
        self.cli("confirm", folder, "other", success=False)
        self.cli("begin", folder, success=False)

    def test_discover_from_uploaded_pdf(self):
        prepared = json.loads(self.prepare("backend"))["folder"]
        fixture = [
            ("good", "Backend Intern", "Cochin", "hybrid", "Python and PostgreSQL"),
            ("weak", "Backend Intern", "Kochi", "onsite", "Sales"),
            ("wrong-city", "Backend Intern", "Bengaluru", "hybrid", "Python"),
            ("wrong-mode", "Backend Intern", "Kochi", "remote", "Python"),
            ("wrong-role", "Frontend Intern", "Kochi", "hybrid", "Python"),
            ("unknown", "Backend Intern", "Kochi", "", "Python"),
            ("fake-suffix", "Backend Intern", "Kochi", "hybrid", "Python"),
            ("fake-userinfo", "Backend Intern", "Kochi", "hybrid", "Python"),
            ("fake-unlisted", "Backend Intern", "Kochi", "hybrid", "Python"),
            ("fake-redirect", "Backend Intern", "Kochi", "hybrid", "Python"),
        ]
        urls = {
            "good": "https://www.linkedin.com/jobs/view/100000001/",
            "weak": "https://in.indeed.com/viewjob?jk=sample",
            "fake-suffix": "https://www.linkedin.com.example.org/jobs/view/2",
            "fake-userinfo": "https://www.linkedin.com@example.org/jobs/view/2",
            "fake-unlisted": "https://jobs.example.org/apply/2",
            "fake-redirect": "https://www.linkedin.com/redir/redirect?url=https://example.org",
        }
        (self.cwd / "jobs.json").write_text(json.dumps([
            dict(id=key, title=title, location=location, mode=mode,
                 description=description, url=urls.get(key, f"https://jobs.lever.co/demo/{key}"))
            for key, title, location, mode, description in fixture
        ]))
        result = subprocess.run([
            sys.executable, ROOT / "scripts/discover.py", Path(prepared) / "resume.pdf",
            "--snapshot", "jobs.json", "--role", "backend intern", "--location", "Kochi",
            "--location", "Cochin", "--mode", "hybrid", "--mode", "onsite",
        ], cwd=self.cwd, capture_output=True, text=True, check=True)
        matches = json.loads(result.stdout)["matches"]
        self.assertEqual([job["id"] for job in matches], ["good", "weak"])
        self.assertNotIn("asha@example.org", result.stdout)

    def test_trusted_employer_must_match_exactly(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        from discover import allowed_url
        hosts = {"careers.example.org"}
        self.assertTrue(allowed_url("https://careers.example.org/role/2", hosts))
        self.assertFalse(allowed_url("https://careers.example.org.evil.example/role/2", hosts))
        self.assertFalse(allowed_url("http://careers.example.org/role/2", hosts))
        self.assertFalse(allowed_url("https://careers.example.org:8443/role/2", hosts))

    def test_batch_review_tracking_and_rerun(self):
        command = [sys.executable, ROOT / "scripts/batch.py", EXAMPLES / "candidate.json",
                   EXAMPLES / "preferences.json", "--snapshot", EXAMPLES / "jobs.json",
                   "--reviewed", EXAMPLES / "reviewed.json", "--demo"]
        subprocess.run(command, cwd=self.cwd, check=True, capture_output=True)
        report = json.loads((self.cwd / "batch-report.json").read_text())
        self.assertEqual(report["drafted"], 1)
        self.assertEqual({job["status"] for job in report["jobs"]},
                         {"risk-review", "employer-and-eligibility-review", "draft"})
        manual_report = (self.cwd / "batch-report.json.md").read_text(encoding="utf-8")
        self.assertIn("| Employer and role | Exact location listed | Why it fits | Direct application |",
                      manual_report)
        self.assertIn("[Apply for this role](<https://jobs.lever.co/example-labs/101>)",
                      manual_report)
        self.assertNotIn("https://jobs.lever.co/example-labs/102", manual_report)
        self.assertNotIn("https://jobs.lever.co/example-labs/103", manual_report)
        folder = next(job["folder"] for job in report["jobs"] if job["status"] == "draft")
        self.cli("begin", folder)
        subprocess.run(command, cwd=self.cwd, check=True, capture_output=True)
        self.assertEqual(json.loads((self.cwd / "batch-report.json").read_text())["drafted"], 0)
        self.cli("confirm", folder, "test receipt")
        listing = subprocess.check_output([sys.executable, ROOT / "scripts/tracker.py"],
                                          cwd=self.cwd, text=True)
        self.assertEqual(json.loads(listing)[0]["status"], "confirmed")

    def test_rolling_program_table_has_clickable_application_link(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        from batch import markdown_report
        item = dict(company="Example", title="Internship intake", location="Kochi",
                    mode="onsite", url="https://careers.example.org/program",
                    application_url="https://careers.example.org/program",
                    application_method="email", status="manual-email", rolling=True)
        report = markdown_report([item])
        self.assertIn("## Rolling programs accepting applications", report)
        self.assertIn("| Employer and track | Exact location listed | Direct application |", report)
        self.assertIn("[Employer email instructions](<https://careers.example.org/program>)",
                      report)

    def test_shortlist_then_approved_draft_and_submission_guard(self):
        review = json.loads((EXAMPLES / "reviewed.json").read_text())
        review["demo:101"]["checked_at"] = datetime.now(timezone.utc).isoformat()
        review_path = self.cwd / "reviewed.json"
        review_path.write_text(json.dumps(review), encoding="utf-8")
        command = [sys.executable, ROOT / "scripts/batch.py", EXAMPLES / "candidate.json",
                   EXAMPLES / "preferences.json", "--snapshot", EXAMPLES / "jobs.json",
                   "--reviewed", review_path]
        subprocess.run(command, cwd=self.cwd, check=True, capture_output=True)
        report_path = self.cwd / "batch-report.json"
        self.assertEqual(json.loads(report_path.read_text())["drafted"], 0)
        self.assertFalse((self.cwd / "applications").exists())
        subprocess.run([*command, "--prepare-id", "demo:101"],
                       cwd=self.cwd, check=True, capture_output=True)
        report = json.loads(report_path.read_text())
        self.assertEqual(report["drafted"], 1)
        folder = self.cwd / next(job["folder"] for job in report["jobs"]
                                 if job["status"] == "draft")
        tool = [sys.executable, ROOT / "scripts/submission.py"]
        plan = json.loads(subprocess.check_output([*tool, "plan", folder], text=True))
        destination = plan["destination"]
        def run(action, value):
            return subprocess.run([*tool, action, folder, value], capture_output=True)
        self.assertNotEqual(run("begin", destination).returncode, 0)
        self.assertEqual(run("authorize", plan["digest"]).returncode, 0)
        self.assertNotEqual(run("begin", "https://example.org/other-role").returncode, 0)
        answers = folder / "answers.json"
        answers.write_text("{}", encoding="utf-8")
        self.assertNotEqual(run("begin", destination).returncode, 0)
        updated_plan = json.loads(subprocess.check_output([*tool, "plan", folder], text=True))
        self.assertEqual(run("authorize", updated_plan["digest"]).returncode, 0)
        self.assertEqual(run("begin", destination).returncode, 0)
        self.assertNotEqual(run("begin", destination).returncode, 0)
        self.cli("confirm", folder, "simulated confirmation")

    def test_live_review_rejects_stale_changed_closed_and_unverified_postings(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        self.addCleanup(sys.path.remove, str(ROOT / "scripts"))
        from verification import hold_reason
        job = json.loads((EXAMPLES / "jobs.json").read_text())[0]
        review = json.loads((EXAMPLES / "reviewed.json").read_text())[job["id"]]
        now = datetime(2026, 12, 13, 12, tzinfo=timezone.utc)
        review["checked_at"] = now.isoformat()
        self.assertIsNone(hold_reason(job, review, (), now))
        cases = [
            (dict(job, description="This job has expired on Indeed"), review,
             "posting-closed-or-removed"),
            (job, dict(review, deadline_at="2026-12-12T09:00:00+00:00"),
             "posting-closed-or-removed"),
            (job, dict(review, checked_at="2026-12-11T09:00:00+00:00"), "live-review-stale"),
            (job, dict(review, checked_at="2026-12-13T15:00:00+00:00"), "live-review-stale"),
            (dict(job, location="Bengaluru"), review, "posting-details-mismatch"),
            (dict(job, description="Updated requirements."), review, "posting-details-mismatch"),
            (job, dict(review, apply_control=""), "live-application-unverified"),
            (job, dict(review, application_url="https://example.org/apply"),
             "application-destination-unverified"),
        ]
        for posting, checked, expected in cases:
            with self.subTest(expected=expected, checked=checked):
                self.assertEqual(hold_reason(posting, checked, (), now), expected)
        email_review = dict(review, application_method="email",
                            application_url="https://careers.example.org/role/101")
        self.assertIsNone(hold_reason(job, email_review, {"careers.example.org"}, now))
        self.assertEqual(hold_reason(job, email_review, (), now),
                         "application-destination-unverified")
        fresh = dict(review, posted_at="2026-12-13T09:30:00+05:30",
                     posted_at_evidence="Original publication time on employer ATS")
        self.assertIsNone(hold_reason(job, fresh, (), now, posted_within_hours=24))
        for value, expected in [
            ("2026-12-12T12:00:00Z", "outside-posting-age-window"),
            ("2026-12-12T11:59:59Z", "outside-posting-age-window"),
            ("2026-12-13", "original-posting-time-unverified"),
            ("2026-12-13T13:00:00Z", "original-posting-time-unverified"),
        ]:
            with self.subTest(posted_at=value):
                self.assertEqual(hold_reason(job, dict(fresh, posted_at=value), (), now,
                                             posted_within_hours=24), expected)
        self.assertEqual(hold_reason(job, review, (), now, posted_within_hours=24),
                         "original-posting-time-unverified")
