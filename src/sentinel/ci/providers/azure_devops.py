"""Azure DevOps Pipelines: failed builds of one pipeline, with the test-results artifact and build logs. Read-only."""
from datetime import datetime

from sentinel.ci.bundle import BundleError, RunBundle, bundle_from_files, read_zip
from sentinel.ci.client import CIError


class AzureDevOpsProvider:
    def __init__(self, client, cfg: dict, junit_pattern="*.xml"):
        self.client, self.cfg, self.pattern = client, cfg, junit_pattern

    def failed_runs(self, since: datetime, limit: int):
        api = f"/{self.cfg['organization']}/{self.cfg['project']}/_apis"
        data = self.client.json(f"{api}/build/builds", {
            "definitions": self.cfg["pipeline_id"], "resultFilter": "failed", "$top": limit,
            "minTime": since.strftime("%Y-%m-%dT%H:%M:%SZ"), "api-version": "7.1"})
        for b in data.get("value", [])[:limit]:
            rid = f"ado-{b['id']}"
            link = ((b.get("_links") or {}).get("web") or {}).get("href") or f"ado://build/{b['id']}"
            env = f"Azure DevOps ({(b.get('sourceBranch') or 'unknown branch').removeprefix('refs/heads/')})"
            try:
                arts = self.client.json(f"{api}/build/builds/{b['id']}/artifacts", {"api-version": "7.1"})
                art = next((a for a in arts.get("value", []) if a.get("name") == self.cfg["artifact"]), None)
                if art is None:
                    yield RunBundle(rid, link, env, error=f"No '{self.cfg['artifact']}' artifact on this build.")
                    continue
                files = read_zip(self.client.bytes(art["resource"]["downloadUrl"]))
            except (CIError, BundleError, KeyError) as e:
                yield RunBundle(rid, link, env, error=str(e) if not isinstance(e, KeyError)
                                else "The build artifact has no download link.")
                continue
            try:  # the last few step logs; JUnit output is enough without them
                ids = [x["id"] for x in self.client.json(f"{api}/build/builds/{b['id']}/logs",
                                                         {"api-version": "7.1"}).get("value", [])][-3:]
                log = "\n".join(self.client.text(f"{api}/build/builds/{b['id']}/logs/{i}") for i in ids)
            except (CIError, KeyError):
                log = ""
            yield bundle_from_files(rid, link, env, files, log, self.pattern)
