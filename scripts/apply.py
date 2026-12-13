"""Offline preparation and a durable submission log for one private workspace."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tempfile
from xml.sax.saxutils import escape

STOP = set("a an and as at by for from in of on or the to with using our you we your is are".split())


def terms(text):
    # Preserve C#, C++, .NET and Node.js. Ignore repeated words.
    return set(re.findall(r"\.?[\w]+(?:[.-]\w+)*(?:\+\+|#)?", text.casefold())) - STOP


def select(profile, posting):
    wanted = terms(posting)

    def score(text):
        return len(terms(text) & wanted)

    def ranked(items):
        return sorted(items, key=score, reverse=True)

    chosen = dict(profile)
    chosen["skills"] = ranked(profile["skills"])[:14]
    for section in ("experience", "projects"):
        entries = []
        for item in profile.get(section, []):
            if not item["bullets"]:
                raise ValueError("Every entry needs at least one bullet")
            entries.append(dict(item, bullets=ranked(item["bullets"])[:2]))
        if section == "projects":
            entries.sort(key=lambda x: score(x["title"] + " " + " ".join(x["bullets"])),
                         reverse=True)
        chosen[section] = entries[:2]
    evidence = [line for key in ("experience", "projects")
                for entry in chosen[key] for line in entry["bullets"]]
    if not evidence:
        raise ValueError("Add a project or work experience")
    return chosen, ranked(evidence)[0]


def render(profile, path):
    from pypdf import PdfReader
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph

    canvas = Canvas(str(path), pagesize=(612, 792))
    canvas.setTitle(profile["name"] + " - Resume")
    y = 757

    def line(text, size=11, font="Times-Roman", indent=8, center=False):
        nonlocal y
        # Built-in Times uses WinAnsi. Fail visibly for unsupported names.
        text.encode("cp1252")
        style = ParagraphStyle("resume", fontName=font, fontSize=size,
                               leading=size + 3, alignment=int(center))
        paragraph = Paragraph(escape(text), style)
        width = 536 - indent
        _, height = paragraph.wrap(width, 760)
        y -= height
        if y < 35:
            raise ValueError("One-page limit reached. Shorten bullets or reduce entries.")
        paragraph.drawOn(canvas, 38 + indent, y)

    def heading(text):
        nonlocal y
        y -= 12
        line(text.upper(), 13, indent=0)
        canvas.setLineWidth(0.5)
        canvas.line(38, y - 1, 574, y - 1)
        y -= 6

    def bullet(text):
        canvas.setFont("Times-Roman", 10)
        canvas.drawString(54, y - 11, "•")
        line(text, indent=28)

    line(profile["name"], 26, "Times-Bold", 0, True)
    line(" | ".join([profile["phone"], profile["email"], *profile.get("links", [])]),
         10, indent=0, center=True)
    heading("Education")
    line(profile["education"])
    for section in ("experience", "projects"):
        if profile[section]:
            heading(section)
        for entry in profile[section]:
            dates = entry.get("dates", "")
            title = entry["title"]
            if dates and canvas.stringWidth(title, "Times-Bold", 12) + canvas.stringWidth(
                    dates, "Times-Italic", 11) < 510:
                line(title, 12, "Times-Bold")
                canvas.setFont("Times-Italic", 11)
                canvas.drawRightString(574, y + 3, dates)
            else:
                line(title, 12, "Times-Bold")
                if dates:
                    line(dates, 11, "Times-Italic")
            for item in entry["bullets"]:
                bullet(item)
            y -= 4
    heading("Technical Skills")
    line(", ".join(profile["skills"]))
    if profile.get("achievements"):
        heading("Achievements")
        for item in profile["achievements"][:2]:
            bullet(item)
    canvas.save()
    pages = PdfReader(path).pages
    extracted = " ".join(pages[0].extract_text().split())
    if len(pages) != 1 or any(profile[k] not in extracted for k in ("name", "email")):
        raise ValueError("Check PDF text extraction and contact details")


def prepare(args):
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    posting = args.posting.read_text(encoding="utf-8-sig").strip()
    if not terms(posting) or not profile["skills"]:
        raise ValueError("Supply a posting and verified skills")
    for field in (args.company, args.role, args.id, profile["name"], profile["email"]):
        if not field.strip() or len(field.splitlines()) != 1 or field != field.strip():
            raise ValueError("Use nonempty, single-line identifiers and contact fields")
    chosen, evidence = select(profile, posting)
    identity = [args.company.casefold(), args.id.casefold()]
    key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()[:16]
    root = Path("applications")
    root.mkdir(exist_ok=True)
    folder = root / key
    if folder.exists():
        raise ValueError(f"Existing application: {folder}. Review before continuing.")
    draft = Path(tempfile.mkdtemp(dir=root))
    try:
        render(chosen, draft / "resume.pdf")
        evidence_line = evidence
        if evidence.split()[0] in {"Built", "Tested", "Created", "Added", "Compared",
                                   "Wrote", "Used", "Developed", "Implemented", "Designed"}:
            evidence_line = "I " + evidence[0].lower() + evidence[1:]
        email = (
            f"Application for {args.role} - {profile['name']}\n\n"
            f"Dear {args.company} Hiring Team,\n\n"
            f"I am applying for the {args.role} position at {args.company}. "
            f"{evidence_line}\n\n"
            "I have attached my resume and would welcome the opportunity to discuss "
            "how I could contribute to your team.\n\n"
            f"Best regards,\n{profile['name']}\n{profile['email']}\n{profile['phone']}\n"
        )
        (draft / "email.txt").write_text(email, encoding="utf-8")
        summary = {"folder": str(folder), "company": args.company, "role": args.role,
                   "id": args.id, "projects": [p["title"] for p in chosen["projects"]],
                   "overlap": [s for s in chosen["skills"] if terms(s) and
                               terms(s) <= terms(posting)], "evidence": evidence}
        if getattr(args, "submission", None):
            summary["submission"] = args.submission
        (draft / "review.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        draft.rename(folder)
    finally:
        if draft.exists():
            shutil.rmtree(draft)
    print(json.dumps(summary))


def record(args):
    from tracker import transition

    print(transition(args.folder, args.command, getattr(args, "receipt", None)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("profile", type=Path)
    prep.add_argument("posting", type=Path)
    for flag in ("company", "role", "id"):
        prep.add_argument("--" + flag, required=True)
    for name in ("begin", "confirm"):
        cmd = commands.add_parser(name)
        cmd.add_argument("folder", type=Path)
        if name == "confirm":
            cmd.add_argument("receipt")
    args = parser.parse_args()
    try:
        if args.command == "prepare":
            prepare(args)
        else:
            record(args)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
