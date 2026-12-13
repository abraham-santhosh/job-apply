<p align="center">
  <img src="https://raw.githubusercontent.com/abraham-santhosh/job-apply/main/assets/job-apply-logo.png" alt="Job Apply" width="285">
</p>

# Job Apply

Find relevant openings, check where and how to apply, and prepare a résumé for each role you choose.

[ChatGPT plugin][chatgpt-zip] · [Claude skill][claude-zip] · [Coding agents](#use-with-a-coding-agent) · [Developer demo](#developer-quickstart)

## Get started

| Where you work | How to install |
| --- | --- |
| **ChatGPT** | Download the [plugin ZIP][chatgpt-zip] and upload it from **Plugins → New Plugin**. Availability depends on your workspace. |
| **Claude** | Enable code execution and file creation. Open **Customize → Skills → Upload a skill** and select the [skill ZIP][claude-zip]. |
| **Regular chat** | Paste the [Job Apply prompt](CHAT-PROMPT.md) and attach your résumé. When web search is unavailable, paste the job description too. |

Select Job Apply, attach your résumé, and say something like:

> Find up to five software internships in Kochi or Thiruvananthapuram. Include hybrid and on-site roles that accept final-year students. Show the verified application links and wait for me to pick which ones to draft.

## What to expect

1. **Set your preferences.** Job Apply asks for missing details about roles, location, work mode, and availability before it searches. You can also request jobs originally posted in the last 24 hours.
2. **Review the shortlist.** Verified roles appear with the exact location, résumé fit, and a direct Apply link. Rolling programs appear separately. The skill holds listings when the employer, opening, or destination cannot be confirmed.
3. **Choose what to draft.** Approve specific roles to get tailored one-page PDFs and email drafts based on your résumé.
4. **Apply when ready.** Use the direct links yourself, or separately approve the exact materials and destination in a host with signed-in browser or email tools.

Keep your real résumé, preferences, and drafts in a private workspace. The examples here use fictional data.

## Use with a coding agent

From the root of your working project, clone Job Apply into the skill directory for your agent.

| Agent | Clone destination | Invoke |
| --- | --- | --- |
| Codex | `.agents/skills/job-apply` | `$job-apply` |
| Google Antigravity | `.agents/skills/job-apply` | `/job-apply` |
| Claude Code | `.claude/skills/job-apply` | `/job-apply` |
| Cursor | `.agents/skills/job-apply` | Select **job-apply** in Agent chat |
| Gemini CLI | `.gemini/skills/job-apply` | Run `/skills reload`, then ask for Job Apply |
| OpenCode | `.opencode/skills/job-apply` | Ask it to load Job Apply |
| Copilot in VS Code | `.github/skills/job-apply` | Select `/job-apply` in Copilot Chat |

For example, install it for Codex or Antigravity with:

```bash
git clone https://github.com/abraham-santhosh/job-apply.git .agents/skills/job-apply
```

Other agents can use [SKILL.md](SKILL.md) directly. Install the Python dependencies below if your host can execute the local scripts.

## Developer quickstart

Clone the repository and open its folder. Use Python 3.10 or later. Create and activate a virtual environment, then install the dependencies.

```bash
git clone https://github.com/abraham-santhosh/job-apply.git
cd job-apply
python -m venv .venv
# macOS or Linux
source .venv/bin/activate
# Windows PowerShell instead
# .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

**Run the fictional demo.** The local pipeline uses zero model calls.

```bash
python scripts/batch.py examples/candidate.json examples/preferences.json --snapshot examples/jobs.json --reviewed examples/reviewed.json --demo
```

The demo prepares one résumé and email draft in `applications/`, holds one unverified posting, and flags one suspicious posting. Open `batch-report.json.md` for the shortlist and `batch-report.json` for structured output.

**Run the tests.** The second command requires Node.js.

```bash
python -m unittest discover -s tests -v
node --test tests/autofill.test.mjs
```

<details>
<summary>Using the CLI with real postings</summary>

Copy the fictional [profile](examples/candidate.json), [preferences](examples/preferences.json), and [review record](examples/reviewed.json) into a private workspace as starting points. Set `"posted_within_hours": 24` in preferences if you want to require a posting younger than 24 hours.

Run the batch against a public employer feed or a saved posting snapshot. Use the output fingerprint to tie each review to the exact role. The verified review record requires `url`, `title`, `location`, `mode`, `company`, `fingerprint`, `status: "open"`, `apply_control`, `application_url`, `eligible`, `evidence`, and a timezone-aware `checked_at`. Record `deadline_at` when available. For a posting-age filter, record the original `posted_at` and `posted_at_evidence`. The filter holds listings with an unknown original time and excludes those at or beyond the configured limit.

For an email route, set `application_method: "email"` and use the employer email-instructions page as the application URL. Add its independently verified hostname to `employer_hosts`. Set `rolling: true` for a rolling program. See the [report format](REPORT-FORMAT.md).

Rerun with `--prepare-id POSTING_ID` for each selected role. After the user approves delivery, the host uses `scripts/submission.py` to bind approval to the exact destination and files, then records the receipt with `scripts/apply.py confirm`. See [SKILL.md](SKILL.md) for the approval sequence. Browser or email access comes from the host.

</details>

## Contributors

- [Abraham Santhosh](https://github.com/abraham-santhosh) — Project creator and maintainer.
- ChatGPT (OpenAI) — AI-assisted development, testing, and documentation.

[MIT license](LICENSE)

[chatgpt-zip]: https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-plugin.zip
[claude-zip]: https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-skill.zip
