# Job Apply

Find and rank jobs, tailor a one-page résumé, and prepare application drafts with your coding agent. The Python scripts generate PDFs and email drafts locally without model calls.

## Install for your coding agent

From your working project's root, run the clone command for your agent. Each command installs the complete skill, including its Python scripts and examples.

| Agent | Install command | How to invoke |
| --- | --- | --- |
| Codex | `git clone https://github.com/abraham-santhosh/job-apply.git .agents/skills/job-apply` | Use `$job-apply` |
| Google Antigravity | `git clone https://github.com/abraham-santhosh/job-apply.git .agents/skills/job-apply` | Use `/job-apply` |
| Claude Code | `git clone https://github.com/abraham-santhosh/job-apply.git .claude/skills/job-apply` | Use `/job-apply` |
| Cursor | `git clone https://github.com/abraham-santhosh/job-apply.git .agents/skills/job-apply` | Select `job-apply` from the Agent chat skill menu |
| Gemini CLI | `git clone https://github.com/abraham-santhosh/job-apply.git .gemini/skills/job-apply` | Run `/skills reload`, then ask Gemini to use `job-apply` |
| OpenCode | `git clone https://github.com/abraham-santhosh/job-apply.git .opencode/skills/job-apply` | Ask OpenCode to load and use `job-apply` |
| GitHub Copilot in VS Code | `git clone https://github.com/abraham-santhosh/job-apply.git .github/skills/job-apply` | Select `/job-apply` in Copilot Chat |

For another coding agent, clone the repository and ask it to follow the [SKILL.md](SKILL.md) file at the clone's absolute path.

Install Python 3.10 or later. In the cloned skill directory, create a virtual environment and install the dependencies.

```powershell
# Windows PowerShell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

```bash
# macOS or Linux
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

## Use in Claude or ChatGPT

- **Claude web or desktop.** Enable code execution and file creation, then go to **Customize → Skills → Upload a skill** and select the [Job Apply skill ZIP](https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-skill.zip). Start a chat and ask Claude to use Job Apply. [Claude skill setup](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
- **ChatGPT with plugin upload.** Use **Plugins → New Plugin**, or **Upload plugin** in your workspace's plugin settings, and select [job-apply-plugin.zip](https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-plugin.zip). Plugin upload depends on workspace access. [ChatGPT plugin setup](https://help.openai.com/en/articles/20001256-plugins-in-chatgpt)
- **ChatGPT or Claude without skill uploads.** Paste the [Job Apply chat prompt](CHAT-PROMPT.md) into a chat or Project and attach your résumé. Ask for local review drafts using a job URL or a pasted description. If web search or file creation is unavailable, supply the posting directly and use the résumé text and email draft in chat.

For Antigravity, keep the skill folder under `.agents/skills` in your workspace. Remote sessions can load it when that folder is committed to the attached repository. [Antigravity skill setup](https://antigravity.google/docs/skills/)

## Prepare applications

Give your agent a résumé or a verified candidate profile and either a specific job posting or search criteria. Keep real résumés, profiles, and application outputs in a private directory outside this repository. The agent can use the [fictional profile](examples/candidate.json) as a template and should use the Python interpreter from the skill's virtual environment.

> Use job-apply to shortlist up to five backend internships in Kochi or Bengaluru that accept 2027 graduates. Use my résumé in the private workspace. Verify the employer and eligibility, then prepare tailored PDFs and email drafts. Stop before submitting.

For one application, replace the search criteria with the job URL or paste the description. For form filling, use an agent with access to your signed-in browser. Review the answers and destination before authorizing submission. The agent can prepare drafts locally when a site requires sign-in or when browser access is unavailable.

## Try the fictional demo

From the cloned skill directory, run the following with your virtual environment activated, or replace `python` with the interpreter shown above.

```bash
python scripts/batch.py examples/candidate.json examples/preferences.json --snapshot examples/jobs.json --reviewed examples/reviewed.json --demo
```

The demo creates one résumé and email draft, holds one posting for employer review, and flags one suspicious posting. Look in `applications/` for the draft. The Markdown report `batch-report.json.md` is ready to share in chat. It includes role, employer, location, status, posting link, and a direct application link for verified matches. The JSON report is available in `batch-report.json`.

For a verified role that accepts applications by email, set `application_method` to `email` and use the exact employer careers page with the email instructions as `application_url`. Add that hostname to `employer_hosts` after verifying it. Record the observed instructions in `apply_control`. The role is marked for manual email application. The batch never sends the email. Set `rolling` to `true` for a verified rolling program to place it in the separate table in the [chat report](REPORT-FORMAT.md).

Job Apply shows a shortlist first. Select postings before generating drafts, then review the exact destination and materials before a connected assistant submits. Authenticated browser and email tools are supplied by the host, so availability varies by app and account.

## Draft and submit approved applications

Run the batch with the verified review records to see the shortlist. Rerun it with `--prepare-id POSTING_ID` for each selected role to create separate PDFs and emails. The bundled fictional demo prepares its one approved sample automatically.

For authorized delivery the assistant runs `scripts/submission.py plan FOLDER`. The plan identifies the destination and fingerprints the résumé, email draft where applicable, and confirmed answers in `answers.json`. For email, capture the independently verified employer address in the review's `recipient` field before drafting. After you approve the exact materials, the assistant runs `submission.py authorize FOLDER DIGEST` and `submission.py begin FOLDER DESTINATION`. It then uses its signed-in browser or email tool to deliver the application and stores the observed receipt with `apply.py confirm`. Modified materials or destinations invalidate the approval. In a host without those tools, apply through the links in the shortlist.

## Verify live postings

To search for jobs posted less than 24 hours ago, add that limit when prompting the assistant or set `"posted_within_hours": 24` in your private `preferences.json`. The original employer publication timestamp appears in the report when verified.

Search results, aggregator snippets, and saved job lists are leads. Open the exact role on the employer's site or linked recruiting system. Confirm the title, location, work mode, eligibility and whether its Apply control reaches the application for that role. Hold listings that show a sign-in wall, missing form, redirect to a generic careers page, contradictory location or closed applications.

Run the batch once to obtain the posting fingerprint. The matching entry in `reviewed.json` needs `url`, `title`, `location`, `mode`, `company`, `fingerprint`, `status` set to `open`, `apply_control` containing the observed label, `application_url`, `eligible`, `evidence`, and `checked_at` as a timezone-aware ISO timestamp. Record `deadline_at` in the same format when the employer publishes a deadline. Use `requisition_id` when available. The batch holds stale reviews older than 24 hours, changed postings, destination mismatches and past deadlines. An assistant or reviewer supplies the live observations. The Python command validates the resulting record.

With a posting-age limit, record the employer's original publication timestamp in `posted_at` with an explicit time zone and cite where you observed it in `posted_at_evidence`. A job exactly 24 hours old falls outside a 24-hour window. A date without a time, an edit or repost timestamp, or a search crawl timestamp cannot establish the original posting time. `checked_at` measures recency of verification. `posted_at` measures the age of the listing.

## Contributors

- [Abraham Santhosh](https://github.com/abraham-santhosh) — Project creator and maintainer.
- ChatGPT (OpenAI) — AI-assisted development, testing, and documentation.

[MIT license](LICENSE)
