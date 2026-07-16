"""
dataset.py — accumulates one row per AI review comment into a table
matching the schema in README.md:

PR | Comment | Auth | Payment | DB | Migration | Churn | Call sites | Outcome

Outcome is left blank on Day 1 — that requires re-visiting the PR later
(or immediately, for already-merged PRs) to check what happened after
the comment. Don't fill it in with a guess.
"""

import csv
from pathlib import Path
from typing import Dict, List

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

FIELDNAMES = [
    "repo",
    "pr_number",
    "comment_id",
    "author",
    "file",
    "line",
    "touches_auth",
    "touches_payment",
    "touches_db",
    "touches_migration",
    "churn_commits_90d",
    "call_site_count",
    "outcome",  # fill manually or via later pass: resolved/changed/ignored
]


def append_rows(rows: List[Dict], out_file: str = "dataset.csv") -> Path:
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / out_file
    file_exists = path.exists()
    with open(path, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        if not file_exists:
            writer.writeheader()
        for row in rows:
            # only write known fields, ignore extras silently
            writer.writerow({k: row.get(k, "") for k in FIELDNAMES})
    return path
