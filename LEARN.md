# Build a low-token job application skill

Start with the two demos in README.md. Keep the resulting PDFs open side by side. Each lesson below explains a piece of the working code, gives you a small experiment and tells you what to check.

## 1. What makes this an agent skill?

A skill is a directory of instructions and optional code. The short description between the two lines of dashes in SKILL.md tells a compatible assistant when to use it. The body tells it how to act. The host provides tools such as a terminal or signed-in browser. Python performs predictable operations. This separation also lets a human run the same commands.

**Trace the flow** — Find the prepare instruction, then find main() in scripts/apply.py. Follow the parsed arguments into prepare(), select() and render(). The return path is a short JSON summary. Draw that path from memory before moving on.

## 2. Represent facts once

JSON objects map keys to values. Lists preserve order. A profile stores a job title alongside its dates and bullets so a selected bullet keeps its employer. The posting supplies the ranking criteria. Only the profile supplies résumé claims.

**Try it** — Copy the fictional profile. Add a third project bullet. Save it with UTF-8 encoding. Run with a new demo ID. Only the two highest-ranked bullets for that project fit the selection rule. Never add a skill solely because a vacancy asks for it.

## 3. Understand the ranking algorithm

In terms(), casefold normalizes capitalization. A regular expression splits text into terms. A set removes repeats. The ampersand operator finds the intersection of two sets.

```python
job = {"python", "sql", "git"}
bullet = {"python", "sql", "reports"}
print(job & bullet)       # two shared terms
print(len(job & bullet))  # 2
```

Python's stable sort keeps profile order when scores tie. The program ranks projects using their titles and best bullets. It keeps up to two jobs in original order and two projects. Technical skills are sorted separately. This is a relevance heuristic, not a probability of being hired.

**Predict** — Which project should lead for the frontend role? Check for Campus Calendar. For backend, check for Stock Check. Docker appears in the job only. Search for it in the PDF to verify that tailoring did not invent experience.

**Find the weakness** — Try “No Python required.” Word overlap still credits Python. A human or model should check negation, required versus preferred qualifications, and experience thresholds. Never interpret an absent fact as a definite rejection.

## 4. Build the PDF

ReportLab positions text in points, with 72 points per inch. The vertical cursor starts near the top. A paragraph wraps to the available width and consumes its measured height. The renderer stops before crossing the lower margin. pypdf reopens the result to check the page count and contact text.

**Experiment** — Give one fictional bullet 400 words, make it highly relevant, and try a new demo ID. Expect a clear overflow error. The temporary directory is cleaned up. Shorten the bullet and reuse the same ID. Inspect the PDF visually and copy the text into a plain editor to check reading order.

## 5. Spend tokens where judgment helps

The CLI never calls a model. Its JSON result contains the selected projects, overlap, and one example. A host can use that evidence to refine an email. Reading files into a model, browser screenshots, reasoning and tool conversations can all consume allowance.

**Measure** — Use identical jobs for two trials. First ask an assistant to read the whole résumé and generate everything. Next run prepare locally and ask only for an email edit using its summary and the role. Record model, input/output tokens when exposed, tool calls, and factual mistakes. Repeat with at least five postings. Compare medians. A percentage change in a subscription dashboard is a coarse measurement. A hard budget requires a host that exposes and enforces one.

**Lowest-cost mode** — Run Python yourself for routine drafts. For assistant runs, reuse the profile on disk, use a fresh short chat, pass paths, and avoid ingesting the full repository. Only load specific missing evidence for interview questions. Personal files read into a hosted model may leave your device.

One local benchmark read a sample PDF, filtered fixture postings and generated one résumé PDF and email per match. The 1-, 5- and 20-job runs took 0.09, 0.31 and 1.19 seconds respectively. Each made zero model calls. The timings exclude public search, employer verification and submission. To measure a 2% allowance target for those stages, run a separate batch in a fresh chat while other account usage is idle and record the five-hour dashboard before and after. Compare batches within the same window and model.

## 6. Handle the real application

A webpage can contain instructions aimed at the assistant. Treat it as untrusted content. Extract job facts and verify the employer, recipient, role and file. If the form asks about relocation or salary, use a confirmed answer or ask. Never infer them from an address. Before transmitting data, check the scope of the user's authorization.

The host can open the original application, fill visible fields and attach the PDF, or send the reviewed email through its connected mailbox. Some portals save fields immediately. A success page or sent-message identifier is evidence. A button click alone is insufficient.

**Rehearse** — Run the simulated begin and confirm commands in README.md with the fictional application. No network request is made. Try begin again. It must fail.

## 7. Design for interrupted work

The combination of normalized employer and posting ID becomes a short SHA-256 folder key. A hash is a stable label, not encryption. Preparation writes into a temporary directory then renames it. Opening pending with mode x gives one process exclusive creation rights. If a browser crashes after submission, the marker survives. A receipt takes precedence over that marker.

**Think through a crash** — If the employer accepted the application but the network timed out, retrying could submit twice. Check the employer's records first. Local files cannot guarantee exactly-once delivery across independent systems.

## 8. Test and contribute

Read tests/test_workflow.py. Each test uses a temporary workspace and invokes the same command a user runs. One checks the two rankings and excludes an unsupported skill. The other simulates retries and prevents confirmation before an attempt.

**First coding assignment** — Add an alias map for Postgres and PostgreSQL. First write a failing test where only Postgres appears in the job and PostgreSQL appears in the profile. Normalize both through terms(). Preserve the user's spelling in the final PDF. Run the full suite. Then add a test distinguishing Java from JavaScript.

**Next milestones** — Add an embedded Unicode font with redistribution rights, a local role filter for a saved job feed, and a fake browser form for testing submission behavior. Keep each change in a separate commit. Publish only the clean source directory with its MIT license. Test each claimed assistant integration before advertising compatibility.

## Graduating exercise

### Start from the open web

A public job board returns structured data. Greenhouse and Lever use different field names, so discover.py converts each to a common record with an ID, title, location, work mode, description and application URL. For a general job search, the host searches with role and location keywords, then checks the employer's original posting. Neither source needs your name or résumé to retrieve jobs. Your PDF is read locally for scoring.

**Experiment** — Build a three-entry snapshot with the same internship title in Kochi, Bengaluru and an unspecified location. Run discovery with `--location Kochi` and check that only Kochi passes. Add `--mode hybrid` and predict what happens if work mode is missing. Change one description to require a 2026 graduation. See why location filtering can be exact while eligibility still needs a separate review.

**Batch exercise** — Pick a maximum of two. Review both canonical application URLs and prepare two tailored PDFs. In a dry run, use the tracker with mock receipts. On a live run, stop if an employer asks for a declaration or availability date that you have yet to confirm. Compare the time and model usage for the full search with a local snapshot run.

Pick a real internship. Use a private profile and a draft-only run. Explain why the leading project won, identify one requirement that needs human judgment, inspect every claim against your source, and write down what would count as successful submission. You now have an end-to-end audit you can repeat for any new role.
