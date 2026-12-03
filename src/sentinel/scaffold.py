"""Create a project's `.sentinel/` folder (SPEC-13). Run as: sentinel-init [project_dir]

Safe by default: the kill switch starts ON, so nothing can be created until the owner switches it off.
Never overwrites an existing file.
"""
import json
import sys
from pathlib import Path

PROJECT_YAML = """project: project
kill_switch: true          # ON = every tracker action is blocked. Turn off per project when ready (ACT-9).
budget:
  max_calls: 50
  max_tokens: 100000
thresholds:
  confidence: 0.70
  approval_expiry_days: 7
max_revision_rounds: 2
tracker:
  sandbox_repo: "owner/sandbox-repo"   # a SEPARATE repo, never your project's own issues
llm:
  model: openai/gpt-4o-mini
sources:                   # Teams and Outlook, read-only. Off until filled in and signed in (sentinel-graph-login)
  enabled: false
  tenant_id: ""            # Entra directory (tenant) ID
  client_id: ""            # app registration (public client, device code allowed)
  teams: []                # opted-in channels only: - {team_id: "", channel_id: "", name: ""}
  mail: {}                 # one shared project mailbox: {mailbox: "shared@yourco.com", folder: "Inbox"}
  lookback_days: 7
  max_threads: 10
ci:                        # CI/CD failed runs to bugs (read-only). Token: SENTINEL_CI_TOKEN in .env
  enabled: false
  provider: github_actions # github_actions | azure_devops | jenkins | folder
  environment: "CI"
  lookback_days: 3
  max_runs: 10
  github_actions: {repo: "", workflow: "", artifact: "test-results"}
  azure_devops: {organization: "", project: "", pipeline_id: 0, artifact: "test-results"}
  jenkins: {url: "", job: "", artifact_prefix: "test-results/"}
  folder: {path: ""}
evidence:
  attach_screenshots: false   # screenshots cannot be masked yet; turn on only if tests show no personal data
"""

FILES = {
    "config/project.yaml": PROJECT_YAML,
    "baseline/sow.json": json.dumps({"project_id": "project", "clauses": []}, indent=2) + "\n",
    "baseline/backlog.json": json.dumps({"project_id": "project", "stories": []}, indent=2) + "\n",
    "baseline/sprints.json": json.dumps({"sprints": []}, indent=2) + "\n",
    "audit/.gitignore": "*\n!.gitignore\n",
}


def init_project(project_dir) -> list[str]:
    """Return the files created. Existing files are left alone."""
    root = Path(project_dir) / ".sentinel"
    created = []
    for rel, body in FILES.items():
        p = root / rel
        if p.exists():
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
        created.append(str(p))
    return created


def main() -> None:
    target = sys.argv[1] if len(sys.argv) > 1 else "."
    made = init_project(target)
    print("\n".join(f"created {m}" for m in made) if made else ".sentinel already set up; nothing changed")
    print("Next: fill baseline/sow.json and backlog.json, set tracker.sandbox_repo, then turn the kill switch off "
          "only when you are ready for approved items to be created.")


if __name__ == "__main__":
    main()
