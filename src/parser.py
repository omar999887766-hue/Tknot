"""
parser.py — helpers for making sense of PR file diffs and comment
positions. Kept minimal for Day 1: just enough to answer "what file/line
does this comment refer to."
"""

from typing import Dict, List


def extract_changed_files_summary(pr_files: List[Dict]) -> List[Dict]:
    """
    Reduce the raw GitHub 'files' payload to the fields we actually need.
    """
    return [
        {
            "filename": f["filename"],
            "status": f["status"],  # added / modified / removed / renamed
            "additions": f["additions"],
            "deletions": f["deletions"],
            "changes": f["changes"],
        }
        for f in pr_files
    ]


def extract_comment_location(comment: Dict) -> Dict:
    """
    Pull the file/line a review comment is anchored to. GitHub uses
    'line' for the current position and 'original_line' as a fallback
    if the diff has shifted since the comment was posted.
    """
    return {
        "id": comment.get("id"),
        "author": comment.get("user", {}).get("login"),
        "file": comment.get("path"),
        "line": comment.get("line") or comment.get("original_line"),
        "body": comment.get("body", "").strip(),
        "created_at": comment.get("created_at"),
        "in_reply_to_id": comment.get("in_reply_to_id"),
    }


# Path-based heuristics for Phase 1 signals. Deliberately dumb keyword
# matching for now — refine only if Day-1 data shows it's too noisy.
RISK_KEYWORDS = {
    "auth": ["auth", "login", "session", "token", "jwt", "oauth", "permission"],
    "payment": ["payment", "billing", "stripe", "invoice", "checkout", "charge"],
    "db": ["db", "database", "migration", "schema", "model", "query", "sql"],
    "migration": ["migration", "migrate"],
}


def classify_path_risk(filepath: str) -> Dict[str, bool]:
    lower = filepath.lower()
    return {
        category: any(kw in lower for kw in keywords)
        for category, keywords in RISK_KEYWORDS.items()
    }
