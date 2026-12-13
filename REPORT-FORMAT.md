# Job Apply chat report

## Batch review record

Use the output fingerprint from the first batch run. Each `reviewed.json` entry requires `url`, `title`, `location`, `mode`, `company`, `fingerprint`, `status: "open"`, `apply_control`, `application_url`, `eligible`, `evidence`, and a timezone-aware `checked_at`. Record `deadline_at` when published. A posting-age limit in `posted_within_hours` also requires the original `posted_at` and `posted_at_evidence`.

For email, set `application_method: "email"` and use the verified employer instructions page as `application_url`. Add its hostname to `employer_hosts`. Record the confirmed `recipient` when preparing an email for authorized delivery. Set `rolling: true` for a rolling program. See the fictional record in `examples/reviewed.json`.

## Chat output

Render these as Markdown tables directly in the chat. Replace the placeholders with verified results. Show a clickable Markdown link in the **Direct application** cell of every verified row. Use the destination you actually checked. Include the employer posting as a separate link when its address differs from the application page. Ordinary source citations can accompany the links.

## Verified open roles

| Employer and role | Exact location listed | Why it fits | Direct application |
| --- | --- | --- | --- |
| Employer — Job title | City, site and work mode as listed | One verified résumé detail that matches the role | [Apply for this role](VERIFIED_APPLICATION_URL) · [Employer posting](VERIFIED_POSTING_URL) |

## Rolling programs accepting applications

| Employer and track | Exact location listed | Direct application |
| --- | --- | --- |
| Employer — Program track | City, site and work mode as listed | [Employer internship form](VERIFIED_APPLICATION_URL) |

For email applications use a checked employer instructions page, or a clickable email address explicitly published for that role. Mark sign-in requirements, published deadlines, and verified original posting times in the application cell when relevant. Include only verified, accepting rolling programs in their table. If nothing qualifies, say so instead of adding placeholder rows. Put closed, ineligible, or unverified postings below the tables with a short reason and omit Apply links for them.
