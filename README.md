<p align="center">
  <img src="https://raw.githubusercontent.com/abraham-santhosh/job-apply/main/assets/job-apply-logo.png" alt="Job Apply" width="285">
</p>

# Job Apply

Find relevant openings, check where and how to apply, and prepare a résumé for each role you choose.

[ChatGPT plugin][chatgpt-zip] · [Claude skill][claude-zip] · [Coding agents](#use-with-a-coding-agent) · [Developer setup](#developer-quickstart)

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

Clone Job Apply into the folder for your agent, then open the project and start the skill.

| Agent | Install folder | Start Job Apply |
| --- | --- | --- |
| Claude Code | `.claude/skills/job-apply` | `/job-apply` |
| Codex | `.agents/skills/job-apply` | `$job-apply` |
| Google Antigravity | `.agents/skills/job-apply` | `/job-apply` |
| Gemini CLI | `.gemini/skills/job-apply` | Ask Gemini to use Job Apply |
| OpenCode | `.opencode/skills/job-apply` | Ask OpenCode to use Job Apply |

Example for Codex and Antigravity

```bash
git clone https://github.com/abraham-santhosh/job-apply.git .agents/skills/job-apply
```

For Gemini CLI, sign in, trust the project folder, and run `/skills reload`.

With another agent, use [SKILL.md](SKILL.md) directly.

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

## Contributors

- [Abraham Santhosh](https://github.com/abraham-santhosh) — Project creator and maintainer.
- ChatGPT (OpenAI) — AI-assisted development, testing, and documentation.

[MIT license](LICENSE)

[chatgpt-zip]: https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-plugin.zip
[claude-zip]: https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-skill.zip
