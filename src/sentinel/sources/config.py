"""Source config and the DAT-3 rules: opted-in channels only, no chats, one shared mailbox (never a personal one).

Sources are off by default. Nothing is read until `sources.enabled` is true and every ID is named explicitly.
"""
import copy
from datetime import datetime, timedelta, timezone

from sentinel.sources.graph_auth import AuthRequired
from sentinel.sources.outlook import OutlookMailSource
from sentinel.sources.teams import TeamsChannelSource


class SourceConfigError(ValueError):
    pass


def _wild(v) -> bool:
    return isinstance(v, str) and (("*" in v) or v.strip().lower() in {"all", "any"})


def _need(d: dict, key: str, where: str):
    v = d.get(key)
    if not isinstance(v, str) or not v.strip():
        raise SourceConfigError(f"{where}: {key} is required")
    if _wild(v):
        raise SourceConfigError(f"{where}: wildcards are not allowed; name it explicitly (DAT-3)")
    return v.strip()


def validate(cfg: dict | None) -> dict:
    """Return the config with defaults, or raise SourceConfigError with a plain message."""
    if not cfg or not cfg.get("enabled"):
        raise SourceConfigError("Teams and Outlook sources are not enabled for this project. "
                                "Fill in `sources` in .sentinel/config/<project>.yaml and set enabled: true.")
    out = copy.deepcopy(cfg)
    _need(out, "tenant_id", "sources")
    _need(out, "client_id", "sources")
    teams = out.get("teams") or []
    for i, ch in enumerate(teams):
        where = f"sources.teams[{i}]"
        if any("chat" in k.lower() for k in ch):
            raise SourceConfigError(f"{where}: chats are not supported; 1:1 and group chats are excluded (DAT-3)")
        _need(ch, "team_id", where)
        _need(ch, "channel_id", where)
    mail = out.get("mail") or {}
    if mail:
        mb = _need(mail, "mailbox", "sources.mail.mailbox")
        if "@" not in mb:
            raise SourceConfigError("sources.mail.mailbox must be the email address of the shared project mailbox")
        mail["folder"] = _need({"folder": mail.get("folder", "Inbox")}, "folder", "sources.mail")
    if not teams and not mail:
        raise SourceConfigError("Add at least one Teams channel or a shared mailbox under `sources`.")
    out["teams"], out["mail"] = teams, mail
    out["lookback_days"] = out.get("lookback_days", 7)
    out["max_threads"] = out.get("max_threads", 10)
    if not isinstance(out["lookback_days"], int) or not 1 <= out["lookback_days"] <= 30:
        raise SourceConfigError("sources.lookback_days must be a whole number from 1 to 30")
    if not isinstance(out["max_threads"], int) or not 1 <= out["max_threads"] <= 50:
        raise SourceConfigError("sources.max_threads must be a whole number from 1 to 50")
    return out


def check_not_personal(client, mailbox: str) -> None:
    me = client.get("/me", params={"$select": "userPrincipalName,mail"})
    own = {(me.get("userPrincipalName") or "").lower(), (me.get("mail") or "").lower()} - {""}
    if mailbox.strip().lower() in own:
        raise SourceConfigError("That is the signed-in user's own personal mailbox. Personal mailboxes are "
                                "excluded (DAT-3); use a shared project mailbox.")


def _utcnow():
    return datetime.now(timezone.utc)


class SourceSetup:
    def __init__(self, cfg, auth=None, client=None, clock=_utcnow):
        self.cfg, self.auth, self.client, self.clock = cfg or {}, auth, client, clock

    def build(self, now=None):
        """Validate, then return (sources, max_threads). Raises SourceConfigError, AuthRequired or GraphError."""
        cfg = validate(self.cfg)
        since = (now or self.clock()) - timedelta(days=cfg["lookback_days"])
        sources = []
        if cfg["teams"]:
            sources.append(TeamsChannelSource(self.client, cfg["teams"], since))
        if cfg["mail"]:
            check_not_personal(self.client, cfg["mail"]["mailbox"])
            sources.append(OutlookMailSource(self.client, cfg["mail"]["mailbox"], cfg["mail"]["folder"], since))
        return sources, cfg["max_threads"]

    def status(self) -> dict:
        """What is set up, with no secrets and no message content."""
        out = {"enabled": bool((self.cfg or {}).get("enabled")), "problems": []}
        try:
            v = validate(self.cfg)
            out.update(teams_channels=len(v["teams"]), shared_mailbox=bool(v["mail"]),
                       lookback_days=v["lookback_days"], max_threads=v["max_threads"])
        except SourceConfigError as e:
            out["problems"].append(str(e))
        if self.auth is not None:
            try:
                self.auth.token()
                out["signed_in"] = True
            except AuthRequired as e:
                out["signed_in"] = False
                out["problems"].append(str(e))
        return out
