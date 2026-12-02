"""Claude Code hook checks for the Sentinel plugin (SPEC-13). Keep imports light: this runs on every prompt.

Usage from hooks.json:  python -m sentinel.hook prompt   |   python -m sentinel.hook approve
Both read the hook JSON from stdin and print the hook decision JSON.
"""
import json
import os
import re
import sys

from sentinel.config import load_project
from sentinel.guardrails.denylist import CLIENT_IDENTIFIERS, KNOWN_NAMES

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
BLOCK_MSG = ("This prompt contains an email address, a client name or a known team name. "
             "Do not paste raw discussion text into Claude Code: save it to a file and pass the file path, "
             "so Sentinel masks it before any model sees it.")


def check_prompt(prompt: str) -> str | None:
    """Return a reason to block the prompt, or None. Hooks can block but cannot rewrite."""
    low = prompt.lower()
    if EMAIL.search(prompt) or any(n.lower() in low for n in KNOWN_NAMES + CLIENT_IDENTIFIERS):
        return BLOCK_MSG
    return None


def approve_decision(project: str, config_dir=None) -> tuple[str, str]:
    """A person is asked on every approve. If the kill switch is on, deny outright (ACT-9)."""
    if load_project(project, config_dir).get("kill_switch"):
        return "deny", f"The kill switch is on for {project}. Approving is blocked."
    return "ask", "Approving creates a real issue in the tracker. A person must confirm."


def _config_dir():
    """Same folder the MCP server uses: SENTINEL_HOME, else <project>/.sentinel (Claude Code sets CLAUDE_PROJECT_DIR)."""
    home = os.environ.get("SENTINEL_HOME")
    if not home and os.environ.get("CLAUDE_PROJECT_DIR"):
        home = os.path.join(os.environ["CLAUDE_PROJECT_DIR"], ".sentinel")
    return os.path.join(home, "config") if home else None


def main(argv=None) -> int:
    mode = (argv or sys.argv[1:] or [""])[0]
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        data = {}
    if mode == "prompt":
        reason = check_prompt(data.get("prompt", ""))
        if reason:
            print(json.dumps({"decision": "block", "reason": reason}))
        return 0
    if mode == "approve":
        project = os.environ.get("SENTINEL_PROJECT", "project")
        try:
            decision, reason = approve_decision(project, _config_dir())
        except (OSError, ValueError):
            decision, reason = "deny", "Sentinel config could not be read, so approving is blocked."
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                                 "permissionDecision": decision,
                                                 "permissionDecisionReason": reason}}))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
