# job-apply

Turn a verified profile and a job description into a one-page PDF, an email draft and a small review record. The Python commands run offline with zero model calls. An assistant with browser or mail access can complete an authorized application. No API key required for preparation.

[Learn by building](LEARN.md) · [Skill instructions](SKILL.md) · [MIT license](LICENSE)

## Version 2 batch demo

From the extracted folder after installing requirements, run with your virtual environment's Python.

```text
python scripts/batch.py examples/candidate.json examples/preferences.json --snapshot examples/jobs.json --reviewed examples/reviewed.json
python scripts/tracker.py
python -m unittest discover -s tests -v
node --test tests/autofill.test.mjs
```

The fictional batch creates one résumé and email draft, holds one posting for employer review, and flags one fee or credential request. Outputs live in applications/ and batch-report.json. The report includes elapsed seconds and model-call count for the local command.

Run `python scripts/benchmark.py` to repeat the 1-, 5-, 10- and 20-draft benchmarks with fictional data. One Windows run prepared 10 drafts in 0.88 seconds with zero model calls. The benchmark excludes portal access, live employer verification and the assistant's subscription usage. The five-hour 2% target requires an isolated live run.

For real work, keep the profile, preferences, snapshots, review records and outputs in a private directory. See the example JSON files. Saved preferences include role phrases, location alternatives, modes, limit, and optional public board slugs or exact employer hostnames. Keep any graduation, pay, timing or sponsorship constraints in requirements for the reviewer. Before recording eligible=true, verify those requirements and corroborate the posting on the employer's official careers site or its linked recruiting system. Save that evidence in reviewed.json, keyed by the posting ID. Use requisition_id for a canonical identifier across sources when available. A matching hostname and risk scan alone cannot verify a listing.

The browser layer uses a signed-in host session. If it exposes a Playwright-compatible page to JavaScript, import fillContact from scripts/autofill.mjs and pass that page, the exact reviewed application URL and verified contact fields. The adapter fills uniquely labelled contact fields. Use the host's file picker for the résumé and its browser tools for remaining questions and review. It supports no automated submit operation. Sign-in or a verification challenge can require user interaction. The adapter's tests use a page double, and live portal behavior and named assistant integration still require individual runs.

## First run

Use Python 3.10+ in the extracted job-apply folder. On Windows PowerShell run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts/apply.py prepare examples/candidate.json examples/backend.txt --company "Example Labs" --role "Backend Intern" --id demo-backend
.\.venv\Scripts\python.exe scripts/apply.py prepare examples/candidate.json examples/frontend.txt --company "Example Studio" --role "Frontend Intern" --id demo-frontend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

For macOS/Linux create the environment with `python3 -m venv .venv` and substitute `.venv/bin/python` for the Windows executable. Use the printed folder to find resume.pdf, email.txt and review.json. Repeating a company and ID deliberately stops.

## Use with your assistant

Open the folder as a project. In a host supporting Agent Skills, add the whole job-apply directory to its skill search path. For other coding assistants use this prompt with the absolute path to SKILL.md and the virtual environment's Python executable.

> Follow job-apply/SKILL.md. Use my private workspace for all personal data. Prepare a draft for the supplied job. Show me the match evidence, uncertainties and output paths. Stop before sending.

For a real run, create a separate private directory outside this source tree. Copy examples/candidate.json there as profile.json. Replace every sample value. Use one short factual sentence per bullet, ideally beginning with a past-tense action verb. Keep experience newest first. Save the job description as job.txt. Run the command **from that private directory** using absolute paths to the script and interpreter. Reuse this workspace across sessions. Use the employer's requisition number or a stable canonical posting URL as the ID.

## Discover from an uploaded résumé

Give the assistant your PDF and your search constraints, for example “Software engineering or backend internships in Kochi or Bengaluru, on-site or hybrid, graduation in 2027, up to five applications.” The assistant asks for missing constraints, finds original public postings, checks eligibility, then prepares matching applications. You can approve the exact shortlist together and have the assistant submit through its signed-in browser or email tools.

The local discovery command supports employer board slugs from Greenhouse and Lever. For example, replace the board slug below with one from an employer's careers page. Use the Python executable from your virtual environment.

```text
python scripts/discover.py resume.pdf --board greenhouse:employer-slug --board lever:another-slug --role "software engineer intern" --role "backend intern" --location Kochi --location Cochin --mode onsite --mode hybrid --limit 5
```

Repeated roles, locations and modes are alternatives within each filter. Multiword phrases must appear in the title or location as written. The optional work-mode filter uses board metadata or hints in the location field. Omit it when there is no work-mode preference. For remote roles, check eligible applicant regions and time zones in the full description. Unknown metadata may exclude a match from the strict filter. The assistant can inspect the original posting separately.

For other sources, the host can pass `--snapshot jobs.json`. The snapshot is a JSON array of objects with `id`, `title`, `location`, `description`, `url`, and optional `mode` (remote, hybrid or onsite). Keep snapshots private. The command prints compact metadata and writes full matched descriptions to shortlist.json. Resume text stays inside the process. The public feed request contains the employer slug only.

## Delivery

Discovery accepts HTTPS posting URLs on the listed LinkedIn, Indeed, Naukri, Internshala, Greenhouse, Lever and Ashby hosts. Custom careers sites require an exact `--employer-host` that you independently verified from the employer's official website. The allowlist filters links. Verify the employer, the role and the final destination separately before sending personal data.

The host supplies authenticated browser or mail access. Review the prepared materials, identify the exact destination and authorize the application. The assistant follows SKILL.md. For a manual rehearsal use only a fictional folder. Substitute its printed path for FOLDER.

```text
python scripts/apply.py begin FOLDER
python scripts/apply.py confirm FOLDER "SIMULATED-001"
```

These commands record state in applications/tracker.sqlite3. Pending means delivery is uncertain. Reconcile with sent mail or the employer before proceeding. The tracker also recognizes legacy pending and receipt files. Keep one private workspace and stable IDs to preserve duplicate protection.

## Scope

This release selects and reorders verified statements. It uses a Jake-style single-column layout with built-in Times fonts and Windows-1252 characters. Unsupported text or overflow stops preparation. Check the rendered PDF, especially long links. Contact URLs are plain text. Parser testing covers local text extraction. No commercial ATS score is implied.

Discovery fetches public Greenhouse and Lever employer feeds. Broader web discovery, semantic eligibility review, site navigation, application questions and final submission use the host assistant and its tools. Portal access varies. See LEARN.md for measuring allowance and extending coverage.

Contributions should include a fictional example and a test for the changed behavior. Keep personal data out of source control, screenshots and issue reports.
