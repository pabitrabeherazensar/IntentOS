"""CI config and setup. Off by default; every name is explicit (no wildcards); the read token comes from the
environment only (DAT-6, DAT-7).

  SENTINEL_CI_TOKEN   read-only token (GitHub token, Azure DevOps PAT, or Jenkins API token)
  SENTINEL_CI_USER    Jenkins user name (Jenkins only)
"""
import base64
import copy
import os
import re
from datetime import datetime, timedelta, timezone

from sentinel.ci.client import CIClient
from sentinel.ci.providers.azure_devops import AzureDevOpsProvider
from sentinel.ci.providers.folder import FolderProvider
from sentinel.ci.providers.github_actions import GitHubActionsProvider
from sentinel.ci.providers.jenkins import JenkinsProvider

PROVIDERS = ("github_actions", "azure_devops", "jenkins", "folder")
_REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class CIConfigError(ValueError):
    pass


def _need(block: dict, key: str, where: str) -> str:
    v = block.get(key)
    if not isinstance(v, str) or not v.strip():
        raise CIConfigError(f"{where}.{key} is required")
    if "*" in v:
        raise CIConfigError(f"{where}.{key}: wildcards are not allowed; name it explicitly")
    return v.strip()


def _int(cfg: dict, key: str, default: int, lo: int, hi: int) -> int:
    v = cfg.get(key, default)
    if not isinstance(v, int) or isinstance(v, bool) or not lo <= v <= hi:
        raise CIConfigError(f"ci.{key} must be a whole number from {lo} to {hi}")
    return v


def validate(cfg: dict | None) -> dict:
    """Return the config with defaults, or raise CIConfigError with a plain message."""
    if not cfg or not cfg.get("enabled"):
        raise CIConfigError("CI sync is not enabled for this project. Fill in `ci` in "
                            ".sentinel/config/<project>.yaml and set enabled: true.")
    out = copy.deepcopy(cfg)
    prov = out.get("provider")
    if prov not in PROVIDERS:
        raise CIConfigError(f"ci.provider must be one of: {', '.join(PROVIDERS)}")
    out["lookback_days"] = _int(out, "lookback_days", 3, 1, 30)
    out["max_runs"] = _int(out, "max_runs", 10, 1, 50)
    out.setdefault("junit_pattern", "*.xml")
    b = out.get(prov) or {}
    where = f"ci.{prov}"
    if prov == "github_actions":
        repo = _need(b, "repo", where)
        if not _REPO.match(repo):
            raise CIConfigError(f"{where}.repo must be owner/name")
        _need(b, "workflow", where)
        b.setdefault("artifact", "test-results")
    elif prov == "azure_devops":
        _need(b, "organization", where)
        _need(b, "project", where)
        pid = b.get("pipeline_id")
        if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
            raise CIConfigError(f"{where}.pipeline_id must be a positive number")
        b.setdefault("artifact", "test-results")
    elif prov == "jenkins":
        url = _need(b, "url", where)
        if not re.match(r"^https?://", url):
            raise CIConfigError(f"{where}.url must start with https:// or http://")
        _need(b, "job", where)
        b.setdefault("artifact_prefix", "")
    else:
        _need(b, "path", where)
    for k in ("artifact",):
        if k in b:
            _need(b, k, where)
    out[prov] = b
    return out


def _utcnow():
    return datetime.now(timezone.utc)


def _basic(user: str, token: str) -> str:
    return "Basic " + base64.b64encode(f"{user}:{token}".encode()).decode()


class CISetup:
    def __init__(self, cfg, env=None, session=None, clock=_utcnow):
        self.cfg, self.env, self.session, self.clock = cfg or {}, os.environ if env is None else env, session, clock

    def _client(self, cfg: dict) -> CIClient:
        token = self.env.get("SENTINEL_CI_TOKEN")
        if not token:
            raise CIConfigError("Set SENTINEL_CI_TOKEN in .env to a read-only token for your CI system.")
        prov = cfg["provider"]
        if prov == "github_actions":
            return CIClient("https://api.github.com", {"Authorization": f"Bearer {token}",
                                                       "Accept": "application/vnd.github+json"}, self.session)
        if prov == "azure_devops":
            return CIClient("https://dev.azure.com", {"Authorization": _basic("", token)}, self.session)
        user = self.env.get("SENTINEL_CI_USER")
        if not user:
            raise CIConfigError("Set SENTINEL_CI_USER in .env to the Jenkins user name for the API token.")
        return CIClient(cfg["jenkins"]["url"], {"Authorization": _basic(user, token)}, self.session)

    def build(self):
        """Validate, then return (provider, {since, max_runs, environment}). Reads nothing yet."""
        cfg = validate(self.cfg)
        prov, pattern = cfg["provider"], cfg["junit_pattern"]
        if prov == "folder":
            from pathlib import Path

            if not Path(cfg["folder"]["path"]).is_dir():
                raise CIConfigError("ci.folder.path is not a folder that exists.")
            provider = FolderProvider(cfg["folder"]["path"], pattern)
        else:
            client = self._client(cfg)
            provider = {"github_actions": GitHubActionsProvider, "azure_devops": AzureDevOpsProvider,
                        "jenkins": JenkinsProvider}[prov](client, cfg[prov], pattern)
        return provider, {"since": self.clock() - timedelta(days=cfg["lookback_days"]),
                          "max_runs": cfg["max_runs"], "environment": cfg.get("environment") or None}

    def status(self) -> dict:
        """What is set up. Never includes the token or any run content."""
        out = {"enabled": bool(self.cfg.get("enabled")), "provider": self.cfg.get("provider"), "problems": []}
        try:
            v = validate(self.cfg)
            out.update(lookback_days=v["lookback_days"], max_runs=v["max_runs"])
        except CIConfigError as e:
            out["problems"].append(str(e))
        needs_token = self.cfg.get("provider") != "folder"
        out["token_set"] = bool(self.env.get("SENTINEL_CI_TOKEN")) if needs_token else True
        if needs_token and out["enabled"] and not out["token_set"]:
            out["problems"].append("Set SENTINEL_CI_TOKEN in .env to a read-only token for your CI system.")
        return out
