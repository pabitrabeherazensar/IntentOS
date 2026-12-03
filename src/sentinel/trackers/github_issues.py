"""GitHub Issues adapter for the sandbox repo (EXC-3). Refuses this repo's own issues."""
import base64
import os
import re
import subprocess

import requests

import sentinel.net  # noqa: F401  (OS certificate store)
from sentinel.trackers.render import marker

API = "https://api.github.com"
EVIDENCE_BRANCH = "sentinel-evidence"


class UnsafeRepo(Exception):
    pass


def _own_repo() -> str | None:
    try:
        url = subprocess.run(["git", "remote", "get-url", "origin"], capture_output=True, text=True,
                             timeout=5).stdout.strip()
    except Exception:
        return None
    return url.removesuffix(".git").split("github.com")[-1].lstrip(":/") or None


class GitHubIssuesTracker:
    def __init__(self, repo, token=None, session=None, own_repo="auto"):
        own = _own_repo() if own_repo == "auto" else own_repo
        if not repo or "/" not in repo:
            raise UnsafeRepo("a sandbox repo as owner/name is required")
        if own and repo.lower() == own.lower():
            raise UnsafeRepo("never write to this project's own repo issues")
        self.repo = repo
        self._token = token or os.environ["SANDBOX_TRACKER_WRITE_TOKEN"]
        self._s = session or requests
        self._created: dict[str, str] = {}  # the issue list API can lag right after a create

    def __repr__(self):
        return f"GitHubIssuesTracker(repo={self.repo!r})"

    def _h(self):
        return {"Authorization": f"Bearer {self._token}", "Accept": "application/vnd.github+json"}

    def create_issue(self, issue: dict) -> str:
        r = self._s.post(f"{API}/repos/{self.repo}/issues", headers=self._h(), timeout=30,
                         json={"title": issue["title"], "body": issue["body"], "labels": issue["labels"]})
        if r.status_code != 201:
            raise RuntimeError(f"issue create failed: {r.status_code}")
        url = r.json()["html_url"]
        self._created[issue["dedupe_key"]] = url
        return url

    def add_comment(self, issue_id: str, body: str) -> None:
        number = issue_id.rstrip("/").split("/")[-1]
        r = self._s.post(f"{API}/repos/{self.repo}/issues/{number}/comments", headers=self._h(),
                         json={"body": body}, timeout=30)
        if r.status_code != 201:
            raise RuntimeError(f"comment failed: {r.status_code}")

    def find_by_dedupe_key(self, key: str) -> str | None:
        if key in self._created:
            return self._created[key]
        page = 1
        while True:
            r = self._s.get(f"{API}/repos/{self.repo}/issues", headers=self._h(), timeout=30,
                            params={"state": "all", "per_page": 100, "page": page})
            if r.status_code != 200:
                raise RuntimeError(f"issue list failed: {r.status_code}")
            items = r.json()
            for it in items:
                if marker(key) in (it.get("body") or ""):
                    return it["html_url"]
            if len(items) < 100:
                return None
            page += 1

    # ---- evidence (SPEC-15) -------------------------------------------------------------------
    def _ensure_evidence_branch(self) -> None:
        r = self._s.get(f"{API}/repos/{self.repo}/branches/{EVIDENCE_BRANCH}", headers=self._h(), timeout=30)
        if r.status_code == 200:
            return
        if r.status_code != 404:
            raise RuntimeError(f"evidence branch check failed: {r.status_code}")
        repo = self._s.get(f"{API}/repos/{self.repo}", headers=self._h(), timeout=30)
        default = repo.json()["default_branch"]
        ref = self._s.get(f"{API}/repos/{self.repo}/git/ref/heads/{default}", headers=self._h(), timeout=30)
        made = self._s.post(f"{API}/repos/{self.repo}/git/refs", headers=self._h(), timeout=30,
                            json={"ref": f"refs/heads/{EVIDENCE_BRANCH}", "sha": ref.json()["object"]["sha"]})
        if made.status_code != 201:
            raise RuntimeError(f"evidence branch create failed: {made.status_code}")

    def store_evidence(self, folder: str, files: list[tuple[str, bytes]]) -> list[str]:
        """Commit evidence files to the evidence branch of the sandbox repo and return a link for each."""
        self._ensure_evidence_branch()
        urls = []
        for name, data in files:
            safe = re.sub(r"[^A-Za-z0-9._-]", "_", name)
            path = f"evidence/{folder}/{safe}"
            url = f"{API}/repos/{self.repo}/contents/{path}"
            existing = self._s.get(url, headers=self._h(), timeout=30, params={"ref": EVIDENCE_BRANCH})
            body = {"message": f"Evidence for approved bug ({safe})", "branch": EVIDENCE_BRANCH,
                    "content": base64.b64encode(data).decode()}
            if existing.status_code == 200:
                body["sha"] = existing.json()["sha"]
            put = self._s.put(url, headers=self._h(), json=body, timeout=30)
            if put.status_code not in (200, 201):
                raise RuntimeError(f"evidence upload failed: {put.status_code}")
            urls.append(f"https://github.com/{self.repo}/blob/{EVIDENCE_BRANCH}/{path}")
        return urls
