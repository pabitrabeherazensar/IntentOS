"""Per-project kill switch (ACT-9). Stops Tier 1 and Tier 2 actions."""
from sentinel.config import load_project


class ActionBlocked(Exception):
    pass


def check(project, tier, audit, config_dir=None, **ctx):
    if load_project(project, config_dir).get("kill_switch"):
        audit.append(spec="SPEC-09", project=project, tier=tier, action="blocked",
                     reason="kill_switch", **ctx)
        raise ActionBlocked(f"kill switch is on for {project}")
