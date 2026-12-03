"""GitHub Actions: failed runs of one workflow, with the test-results artifact and the run log. Read-only."""
from datetime import datetime

from sentinel.ci.bundle import BundleError, RunBundle, bundle_from_files, read_zip
from sentinel.ci.client import CIError


class GitHubActionsProvider:
    def __init__(self, client, cfg: dict, junit_pattern="*.xml"):
        self.client, self.cfg, self.pattern = client, cfg, junit_pattern

    def failed_runs(self, since: datetime, limit: int):
        repo, wf = self.cfg["repo"], self.cfg["workflow"]
        data = self.client.json(f"/repos/{repo}/actions/workflows/{wf}/runs",
                                {"status": "failure", "per_page": limit, "created": f">={since:%Y-%m-%d}"})
        for run in data.get("workflow_runs", [])[:limit]:
            rid = f"gh-{run['id']}"
            link = run.get("html_url") or f"https://github.com/{repo}/actions/runs/{run['id']}"
            env = f"GitHub Actions ({run.get('head_branch') or 'unknown branch'})"
            try:
                arts = self.client.json(f"/repos/{repo}/actions/runs/{run['id']}/artifacts").get("artifacts", [])
                art = next((a for a in arts if a.get("name") == self.cfg["artifact"] and not a.get("expired")), None)
                if art is None:
                    yield RunBundle(rid, link, env, error=f"No '{self.cfg['artifact']}' artifact on this run.")
                    continue
                files = read_zip(self.client.bytes(art["archive_download_url"]))
            except (CIError, BundleError) as e:
                yield RunBundle(rid, link, env, error=str(e))
                continue
            try:  # the run log is nice to have; JUnit output is enough without it
                log = "\n".join(v.decode("utf-8", "replace") for v in
                                read_zip(self.client.bytes(f"/repos/{repo}/actions/runs/{run['id']}/logs")).values())
            except (CIError, BundleError):
                log = ""
            yield bundle_from_files(rid, link, env, files, log, self.pattern)
