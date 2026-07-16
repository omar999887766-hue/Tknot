"""
signals.py — computes the deterministic per-comment signals from the
research protocol.

INTENTIONALLY NOT CALLED from main.py yet. Day 1 goal is proving the
pipeline can observe a review (fetch PR -> files -> comments -> locations).
Wire this in on Day 2, once extraction is confirmed reliable.

No weighting/combining happens here — that's a Phase 4 decision, made
only after individual signals are checked for correlation with outcomes.
Do not add a combined "risk_score" function until then.
"""

from typing import Dict
from .parser import classify_path_risk


def compute_signals(
    filepath: str,
    call_site_count: int = None,
    churn_commits: int = None,
) -> Dict:
    """
    Returns raw signal columns for one commented file — no scoring,
    no weights. Each key becomes a column in the dataset.
    """
    risk = classify_path_risk(filepath)
    return {
        "touches_auth": risk["auth"],
        "touches_payment": risk["payment"],
        "touches_db": risk["db"],
        "touches_migration": risk["migration"],
        "churn_commits_90d": churn_commits,  # fill in from GitHubClient
        "call_site_count": call_site_count,  # left None until Day 3+;
        # requires either a language-aware call graph or a cheap proxy
        # like grep-counting the function name across the repo. Don't
        # over-engineer this before Day 1's extraction is solid.
    }
