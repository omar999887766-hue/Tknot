"""
main.py — Day 1 goal, nothing more:

    Can Tknot extract data from one GitHub PR?
      - fetch PRs
      - fetch review comments
      - identify changed files
      - locate the commented lines

No scoring. No ranking. No UI. Just print the deliverable shape from
README.md and confirm it's real.

Usage:
    python -m src.main OWNER REPO PR_NUMBER
    python -m src.main expressjs express 6142

    # or, to let it find a PR with AI reviewer comments for you:
    python -m src.main OWNER REPO --find
"""

import sys
import argparse

from .github import GitHubClient, is_ai_reviewer
from .parser import extract_changed_files_summary, extract_comment_location


def run(owner: str, repo: str, pr_number: int, ai_only: bool = True):
    client = GitHubClient()

    print(f"Fetching PR #{pr_number} from {owner}/{repo}...")
    pr = client.get_pr(owner, repo, pr_number)

    files = client.get_pr_files(owner, repo, pr_number)
    files_summary = extract_changed_files_summary(files)

    raw_comments = client.get_pr_review_comments(owner, repo, pr_number)
    if ai_only:
        raw_comments = [c for c in raw_comments if is_ai_reviewer(c)]
    comments = [extract_comment_location(c) for c in raw_comments]

    # --- This block IS today's deliverable ---
    print()
    print(f"Repository: {owner}/{repo}")
    print(f"PR #{pr_number}: {pr.get('title')}")
    print(f"State: {pr.get('state')} (merged: {pr.get('merged', False)})")
    print(f"Files changed: {len(files_summary)}")
    print(f"AI comments: {len(comments)}" + (" (AI reviewers only)" if ai_only else " (all reviewers)"))
    print()

    if not comments:
        print("No AI reviewer comments found on this PR.")
        print("Either: (a) this PR predates AI review adoption on this repo,")
        print("(b) the bot login isn't in KNOWN_AI_REVIEWER_LOGINS yet — check")
        print("    github.py and add it, or (c) try --find to search for one.")
        return files_summary, comments

    for i, c in enumerate(comments, start=1):
        print(f"Comment #{i}")
        print(f"  File: {c['file']}")
        print(f"  Line: {c['line']}")
        print(f"  Author: {c['author']}")
        print(f"  Body: {c['body'][:100]}{'...' if len(c['body']) > 100 else ''}")
        print()

    return files_summary, comments


def find_pr_with_ai_comments(owner: str, repo: str):
    client = GitHubClient()
    print(f"Searching {owner}/{repo} for PRs with known AI reviewer comments...")
    candidates = client.search_prs_with_ai_comments(owner, repo, max_results=5)
    if not candidates:
        print("None found. Try a different repo, or widen KNOWN_AI_REVIEWER_LOGINS.")
        sys.exit(1)
    print(f"Found candidates: {candidates}")
    return candidates[0]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("owner")
    p.add_argument("repo")
    p.add_argument("pr_number", nargs="?", type=int, default=None)
    p.add_argument("--find", action="store_true", help="search for a PR with AI comments")
    p.add_argument("--all-reviewers", action="store_true", help="include human comments too")
    args = p.parse_args()

    if args.find or args.pr_number is None:
        pr_num = find_pr_with_ai_comments(args.owner, args.repo)
    else:
        pr_num = args.pr_number

    run(args.owner, args.repo, pr_num, ai_only=not args.all_reviewers)
