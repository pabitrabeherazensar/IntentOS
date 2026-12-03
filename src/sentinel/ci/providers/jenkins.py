"""Jenkins: failed or unstable builds of one job, with archived test-result files and the console log. Read-only."""
import re
from datetime import datetime

from sentinel.ci.bundle import ALLOWED, RunBundle, base, bundle_from_files, ext
from sentinel.ci.client import CIError

MAX_CONSOLE = 200_000


def job_path(job: str) -> str:
    """'folder/job' -> '/job/folder/job/job'."""
    return "".join(f"/job/{part}" for part in job.strip("/").split("/"))


class JenkinsProvider:
    def __init__(self, client, cfg: dict, junit_pattern="*.xml"):
        self.client, self.cfg, self.pattern = client, cfg, junit_pattern
        self.root = cfg["url"].rstrip("/")

    def failed_runs(self, since: datetime, limit: int):
        jp = job_path(self.cfg["job"])
        data = self.client.json(f"{self.root}{jp}/api/json",
                                {"tree": f"builds[number,url,result,timestamp]{{0,{limit * 3}}}"})
        since_ms = since.timestamp() * 1000
        slug = re.sub(r"[^A-Za-z0-9_-]+", "-", self.cfg["job"]).strip("-")
        wanted = [b for b in data.get("builds", []) if b.get("result") in ("FAILURE", "UNSTABLE")
                  and (b.get("timestamp") or 0) >= since_ms][:limit]
        for b in wanted:
            rid, url = f"jenkins-{slug}-{b['number']}", b["url"].rstrip("/")
            env = f"Jenkins ({self.cfg['job']})"
            try:
                arts = self.client.json(f"{url}/api/json", {"tree": "artifacts[relativePath,fileName]"})
                prefix = self.cfg.get("artifact_prefix") or ""
                files = {}
                for a in arts.get("artifacts", []):
                    rel = a["relativePath"]
                    if rel.startswith(prefix) and ext(rel) in ALLOWED:
                        files[base(rel)] = self.client.bytes(f"{url}/artifact/{rel}")
            except (CIError, KeyError) as e:
                yield RunBundle(rid, b["url"], env, error=str(e) if isinstance(e, CIError)
                                else "The artifact list was not in the expected shape.")
                continue
            try:
                log = self.client.text(f"{url}/consoleText")[-MAX_CONSOLE:]
            except CIError:
                log = ""
            yield bundle_from_files(rid, b["url"], env, files, log, self.pattern)
