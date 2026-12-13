"""Transactional submission tracking in a private applications directory."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import sqlite3


def connect(root):
    db = sqlite3.connect(root / "tracker.sqlite3", isolation_level=None)
    db.execute("""CREATE TABLE IF NOT EXISTS submissions (
        folder TEXT PRIMARY KEY, status TEXT NOT NULL, receipt TEXT,
        updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )""")
    return db


def transition(folder, command, receipt=None):
    if not (folder / "review.json").is_file():
        raise ValueError("Use a prepared application folder")
    with closing(connect(folder.parent)) as db:
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("SELECT status FROM submissions WHERE folder=?",
                              (folder.name,)).fetchone()
        status = previous[0] if previous else "draft"
        if (folder / "receipt.txt").exists():
            status = "confirmed"
        elif status == "draft" and (folder / "pending").exists():
            status = "pending"
        if command == "begin":
            if status != "draft":
                raise ValueError(f"Application is {status}. Check delivery before retrying.")
            status = "pending"
        else:
            if status != "pending" or not receipt or not receipt.strip():
                raise ValueError("A pending application and a nonempty receipt are required")
            status = "confirmed"
        db.execute("""INSERT INTO submissions (folder,status,receipt) VALUES (?,?,?)
                      ON CONFLICT(folder) DO UPDATE SET status=excluded.status,
                      receipt=excluded.receipt, updated=CURRENT_TIMESTAMP""",
                   (folder.name, status, receipt))
        db.commit()
    return status


def entries(root):
    if not root.is_dir():
        return []
    with closing(connect(root)) as db:
        rows = {key: (status, receipt) for key, status, receipt in
                db.execute("SELECT folder,status,receipt FROM submissions")}
    result = []
    for path in sorted(root.glob("*/review.json")):
        folder = path.parent
        review = json.loads(path.read_text(encoding="utf-8"))
        status, receipt = rows.get(folder.name, ("draft", None))
        if (folder / "receipt.txt").is_file():
            status = "confirmed"
            receipt = (folder / "receipt.txt").read_text(encoding="utf-8").strip()
        elif status == "draft" and (folder / "pending").is_file():
            status = "pending"
        result.append(dict(folder=str(folder), company=review["company"], role=review["role"],
                           status=status, receipt=receipt))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path("applications"))
    print(json.dumps(entries(parser.parse_args().root), ensure_ascii=True))
