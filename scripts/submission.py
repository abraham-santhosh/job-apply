"""Bind a host-mediated submission to the exact destination and reviewed files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from tracker import transition


def plan(folder):
    review = json.loads((folder / "review.json").read_text(encoding="utf-8"))
    route = review.get("submission")
    if not route:
        raise ValueError("Prepare this posting from a verified batch before submitting")
    method = route["method"]
    if method == "email":
        destination = route.get("recipient") or ""
        if not re.fullmatch(r"[^@\s<>,;]+@[^@\s<>,;]+\.[^@\s<>,;]+", destination):
            raise ValueError("A verified individual employer email address is required")
    elif method == "form":
        destination = route["url"]
    else:
        raise ValueError("Unsupported application method")
    names = ["resume.pdf"]
    if method == "email":
        names.append("email.txt")
    if (folder / "answers.json").is_file():
        names.append("answers.json")
    files = {name: sha256((folder / name).read_bytes()).hexdigest() for name in names}
    payload = dict(company=review["company"], role=review["role"], id=review["id"],
                   method=method, destination=destination, posting_url=route["posting_url"],
                   files=files)
    return dict(payload, digest=sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest())


def authorize(folder, digest):
    current = plan(folder)
    if digest != current["digest"]:
        raise ValueError("The approval does not match the current destination and materials")
    with TemporaryDirectory(dir=folder) as staging:
        temporary = Path(staging) / "approval.json"
        temporary.write_text(json.dumps(current, indent=2), encoding="utf-8")
        temporary.replace(folder / "submission-approval.json")
    return current


def begin(folder, destination):
    current = plan(folder)
    approved = json.loads((folder / "submission-approval.json").read_text(encoding="utf-8"))
    if approved != current or current["destination"] != destination:
        raise ValueError("Destination or materials changed since approval")
    transition(folder, "begin")
    return current


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("plan", "authorize", "begin"):
        sub = commands.add_parser(command)
        sub.add_argument("folder", type=Path)
        if command == "authorize":
            sub.add_argument("digest")
        if command == "begin":
            sub.add_argument("destination")
    args = parser.parse_args()
    try:
        if args.command == "authorize":
            result = authorize(args.folder, args.digest)
        elif args.command == "begin":
            result = begin(args.folder, args.destination)
        else:
            result = plan(args.folder)
        print(json.dumps(result, ensure_ascii=True))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
