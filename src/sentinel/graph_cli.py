"""Sign in to Microsoft 365 and check the Teams and Outlook setup (SPEC-14).

  sentinel-graph-login   device-code sign-in, run once in a terminal from the project folder
  sentinel-graph-check   who is signed in, which teams and channels exist (names and IDs), and whether each
                         configured source can be read. Message text is never printed.
"""
import os
import sys
from pathlib import Path

from sentinel.sources.config import SourceConfigError, check_not_personal, validate
from sentinel.sources.graph_auth import AuthRequired
from sentinel.sources.graph_client import GraphError


def run_check(setup, client, out=print) -> list[tuple[str, bool, str]]:
    """Return [(name, ok, detail)] for each configured source. Prints names and IDs only."""
    results = []
    try:
        cfg = validate(setup.cfg)
    except SourceConfigError as e:
        out(str(e))
        return [("config", False, str(e))]
    me = client.get("/me", params={"$select": "displayName,userPrincipalName"})
    out(f"Signed in as {me.get('userPrincipalName')}")
    try:
        for team in client.pages("/me/joinedTeams"):
            out(f"Team: {team.get('displayName')}  team_id={team['id']}")
            for ch in client.pages(f"/teams/{team['id']}/channels"):
                out(f"  Channel: {ch.get('displayName')}  channel_id={ch['id']}")
    except GraphError as e:
        out(f"Could not list teams and channels: {e}")
    for ch in cfg["teams"]:
        name = f"teams:{ch.get('name') or ch['channel_id']}"
        try:
            client.get(f"/teams/{ch['team_id']}/channels/{ch['channel_id']}/messages", params={"$top": "1"})
            results.append((name, True, "OK"))
        except GraphError as e:
            results.append((name, False, str(e)))
    if cfg["mail"]:
        mb, folder = cfg["mail"]["mailbox"], cfg["mail"]["folder"]
        try:
            check_not_personal(client, mb)
            client.get(f"/users/{mb}/mailFolders/{folder}/messages", params={"$top": "1", "$select": "id"})
            results.append((f"mail:{mb}", True, "OK"))
        except (GraphError, SourceConfigError) as e:
            results.append((f"mail:{mb}", False, str(e)))
    for name, ok, detail in results:
        out(f"{'OK  ' if ok else 'FAIL'} {name}: {detail}")
    return results


def _setup():
    from sentinel import env

    os.environ.setdefault("SENTINEL_HOME", str(env.home() or Path.cwd() / ".sentinel"))
    return env.make_sources(os.environ.get("SENTINEL_PROJECT", "project"))


def login_main() -> None:
    setup = _setup()
    if not setup.cfg.get("tenant_id") or not setup.cfg.get("client_id"):
        sys.exit("Set sources.tenant_id and sources.client_id in .sentinel/config/project.yaml first.")
    try:
        who = setup.auth.login()
    except AuthRequired as e:
        sys.exit(str(e))
    print(f"Signed in as {who}. Next: run sentinel-graph-check.")


def check_main() -> None:
    setup = _setup()
    try:
        results = run_check(setup, setup.client)
    except (AuthRequired, GraphError) as e:
        sys.exit(str(e))
    sys.exit(0 if results and all(ok for _, ok, _ in results) else 1)
