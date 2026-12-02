# IntentOS Sentinel

Sentinel is a demo project for the team and a reusable template for other teams. It watches project inputs, checks each item against the contracted baseline (SOW and backlog), and proposes stories, bugs and scope decisions that an **owner approves before anything is created or changed**. Today's goal: a working end-to-end MVP on **synthetic data only**, built in one day.

## Read in this order, and only what the task needs

1. `docs/one-day-build.md` for today's scope, schedule, decisions and logged exceptions.
2. The one spec you are building: `docs/specs/SPEC-NN-*.md`.
3. `docs/rulebook.md`: search for the rule IDs the spec lists (for example `EVD-3`). Do not load the whole file.
4. `schemas/*.json` when you touch agent input or output.

## How to work (spec first)

1. Work on **one spec at a time**. Never start a spec marked Draft until the user approves it.
2. Start in plan mode. Write a short plan with fixed headings: goal, approach, design, risks, open questions, test approach. Wait for approval.
3. Write the tests first. Name them after the spec: `test_specNN_...`.
4. Implement the smallest change that passes. Run `pytest -q`.
5. Commit on a branch named `sentinel/spec-NN-short-name`. The commit message names the spec and the rule IDs.
6. Start a fresh session for the next spec, so context stays small.

## Hard rules (never break; full text in `docs/rulebook.md`)

- **PRN-1 / ACT-1:** nothing is created or changed in a tracker without a recorded owner approval.
- **AGT-6:** only `executor.py` writes to a tracker. No other module holds the write token.
- **AGT-1, AGT-4:** every agent input and output validates against a schema in `schemas/`. Invalid output is rejected, never silently repaired. Unknown fields are rejected.
- **EVD-2:** no citation or evidence, no flag. **EVD-7:** if nothing in the baseline matches, raise an open question. Never invent a requirement.
- **DAT-2:** mask names, emails and client identifiers before any text reaches a model. **DAT-1:** synthetic data only. **DAT-7:** no secrets in code, prompts, logs or the repo; keep `.env` out of git.
- **FMT-1, FMT-5:** stories and bugs use Given / When / Then and carry the `AI-generated` label.
- **ACT-6, ACT-7:** writes are idempotent and checked against the dedupe key.
- **ACT-9:** the per-project kill switch stops every Tier 1 and Tier 2 action.
- **RAI-1:** flags attach to work items, never to people.
- **AUD-1, AUD-2:** the audit log is append-only and records input, output, verdict, decision and action.
- **CST-2, CST-7:** every run has a budget cap, and revision loops stop after 2 rounds.

## Decisions for the one-day build (details and exceptions in `docs/one-day-build.md`)

- Tracker: issues in a **separate sandbox GitHub repo**, behind a tracker adapter. Never write to this repo's own issues.
- LLM: **GitHub Models** (free tier), behind an LLM interface so Azure OpenAI is a config swap later. Add a fake LLM client for tests.
- Chat and mail feed: simulated JSON files, behind a source interface.
- Orchestration: LangGraph. Retrieval: BM25. Masking: Presidio.
- Audit log: append-only JSONL file, git-ignored.

## Target layout

```
CLAUDE.md
docs/                  rulebook.md, one-day-build.md, sdd-trace.md, specs/
schemas/               finding.v1.json, draft.v1.json, run-result.v1.json
config/projects/       one YAML per project: kill_switch, budget, thresholds
src/sentinel/
  guardrails/          schema_check, masking, labels, budget, killswitch, audit
  sources/             simulated feed, automation run reader
  context/             baseline loader, BM25 retrieval
  agents/              scope_drift, story_bug, verifier, orchestrator, graph (LangGraph)
  llm/                 base interface, github_models, fake
  trackers/            base interface, github_issues, fake
  executor.py
  demo.py
plugin/                Claude Code plugin (manifest, commands, skills, hooks, .mcp.json)
.claude-plugin/        marketplace.json
data/synthetic/        sow, backlog, threads, sprints, runs (with screenshots)
tests/
```

## Commands to keep working

- `pytest -q`: all tests
- `sentinel-mcp`, `sentinel-hook`, `sentinel-init`: the plugin's MCP server, hooks and project scaffold

## Cost discipline

- Read only the files the task needs. Use targeted searches, not whole-repo reads.
- One spec per session. Summarise and start fresh between specs.
- Keep prompts to the retrieved clauses, never the whole SOW (CST-6).

## When unsure

Ask the user. Do not invent a requirement, do not use real client data, and do not change the rulebook yourself: record a proposed change or exception in `docs/one-day-build.md` and ask.
