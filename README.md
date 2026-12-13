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

From the root of your working project, clone Job Apply into the skill directory for your agent.

| Agent | Clone destination | Invoke | Install check |
| --- | --- | --- | --- |
| Claude Code | `.claude/skills/job-apply` | `/job-apply` | Skill discovered on Windows |
| Gemini CLI | `.gemini/skills/job-apply` | Trust your project folder, run `/skills reload`, then ask it to use Job Apply | Skill discovered on Windows |
| OpenCode | `.opencode/skills/job-apply` | Ask it to load Job Apply | Skill discovered on Windows |
| Codex | `.agents/skills/job-apply` | `$job-apply` | [Documented install path][codex-skills] |
| Google Antigravity | `.agents/skills/job-apply` | `/job-apply` | [Documented install path][antigravity-skills] |

Discovery checks confirm that the agent can find the skill. Live job verification, drafting, and submission through each agent still need end-to-end testing.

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

## Contributors

- [Abraham Santhosh](https://github.com/abraham-santhosh) — Project creator and maintainer.
- ChatGPT (OpenAI) — AI-assisted development, testing, and documentation.

[MIT license](LICENSE)

[chatgpt-zip]: https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-plugin.zip
[claude-zip]: https://github.com/abraham-santhosh/job-apply/releases/latest/download/job-apply-skill.zip
[codex-skills]: https://developers.openai.com/api/reference/cli
[antigravity-skills]: https://antigravity.google/docs/migration/workflows-to-skills/
