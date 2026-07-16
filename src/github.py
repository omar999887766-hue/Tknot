"""
github.py — thin wrapper around the GitHub REST API for pulling
PR metadata, changed files, and review comments.

Auth: set GITHUB_TOKEN in your environment (or a .env file) to raise
your rate limit from 60/hr to 5000/hr. Without a token this will still
work for a handful of PRs, it'll just fail fast if you loop over many.

Get a token: https://github.com/settings/tokens (repo:read is enough,
"public_repo" scope only, no write access needed).
"""

import os
import time
import requests
from typing import List, Dict, Optional

API_BASE = "https://api.github.com"

# Known AI code-review bot account logins. Extend this as you find more —
# check the `user.login` field on real PR comments to confirm exact names,
# bot naming conventions do shift.
KNOWN_AI_REVIEWER_LOGINS = {
    "coderabbitai[bot]",
    "greptile-apps[bot]",
    "graphite-app[bot]",
    "sonarqubecloud[bot]",
    "sourcery-ai[bot]",
    "cursor[bot]",
    "copilot-pull-request-reviewer[bot]",
    "qodo-merge-pro[bot]",
    "codacy-production[bot]",
}


class GitHubClient:
    def __init__(self, token: Optional[str] = None):
        self.token = token or os.environ.get("GITHUB_TOKEN")
        self.session = requests.Session()
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        self.session.headers.update(headers)

    def _get(self, url: str, params: Optional[Dict] = None) -> requests.Response:
        resp = self.session.get(url, params=params)
        if resp.status_code == 403 and "rate limit" in resp.text.lower():
            reset = int(resp.headers.get("X-RateLimit-Reset", time.time() + 60))
            wait = max(reset - int(time.time()), 1)
            print(f"[github.py] Rate limited. Sleeping {wait}s...")
            time.sleep(wait)
            resp = self.session.get(url, params=params)
        resp.raise_for_status()
        return resp

    def _get_all_pages(self, url: str, params: Optional[Dict] = None) -> List[Dict]:
        """GitHub paginates at 30/page by default, 100 max. Walk all pages."""
        params = dict(params or {})
        params["per_page"] = 100
        results = []
        page = 1
        while True:
            params["page"] = page
            resp = self._get(url, params=params)
            batch = resp.json()
            if not batch:
                break
            results.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return results

    def get_pr(self, owner: str, repo: str, pr_number: int) -> Dict:
        """PR metadata: title, state, merged status, base/head, etc."""
        url = f"{API_BASE}/repos/{owner}/{repo}/pulls/{pr_number}"
        return self._get(url).json()

    def get_pr_files(self, owner: str, repo: str, pr_number: int) -> List[Dict]:
        """Files changed in the PR: filename, status, additions, deletions, patch."""
        url = f"{API_BASE}/repos/{owner}/{repo}/pulls/{pr_number}/files"
        return self._get_all_pages(url)

    def get_pr_review_comments(self, owner: str, repo: str, pr_number: int) -> List[Dict]:
        """Line-level review comments (this is where AI reviewers post)."""
        url = f"{API_BASE}/repos/{owner}/{repo}/pulls/{pr_number}/comments"
        return self._get_all_pages(url)

    def get_pr_reviews(self, owner: str, repo: str, pr_number: int) -> List[Dict]:
        """PR-level review summaries (approve/request-changes/comment)."""
        url = f"{API_BASE}/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
        return self._get_all_pages(url)

    def get_file_commit_frequency(
        self, owner: str, repo: str, path: str, since_days: int = 90
    ) -> int:
        """Rough churn signal: how many commits touched this file recently."""
        import datetime

        since = (
            datetime.datetime.utcnow() - datetime.timedelta(days=since_days)
        ).isoformat() + "Z"
        url = f"{API_BASE}/repos/{owner}/{repo}/commits"
        commits = self._get_all_pages(url, params={"path": path, "since": since})
        return len(commits)

    def search_prs_with_ai_comments(
        self, owner: str, repo: str, max_results: int = 20
    ) -> List[int]:
        """
        Find recent closed PRs likely to have AI reviewer comments, by
        searching for known bot logins as commenters. Uses the Search API
        (lower rate limit — 30/min authenticated — so keep max_results small).
        """
        pr_numbers = set()
        for login in KNOWN_AI_REVIEWER_LOGINS:
            url = f"{API_BASE}/search/issues"
            query = f"repo:{owner}/{repo} is:pr commenter:{login}"
            resp = self._get(url, params={"q": query, "per_page": max_results})
            for item in resp.json().get("items", []):
                pr_numbers.add(item["number"])
            if len(pr_numbers) >= max_results:
                break
        return sorted(pr_numbers, reverse=True)[:max_results]


def is_ai_reviewer(comment: Dict) -> bool:
    login = comment.get("user", {}).get("login", "")
    return login in KNOWN_AI_REVIEWER_LOGINS
