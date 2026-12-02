# IntentOS Sentinel

Sentinel watches project inputs (team chat, failed automation runs), checks each item against the contracted baseline (SOW and backlog), and proposes stories, bugs and scope decisions. **An owner approves before anything is created.** This repo is a demo and a template for other teams. It uses synthetic data only.

## For PM, PO and BA (no commands)

Double-click `Start-Sentinel.cmd`. A browser page opens with two pages:

1. **Story and bug assistant.** Enter your name. Pick *New story* and paste a discussion, or *Report a bug* and upload a run result file, a screenshot and a log. Review and edit the draft, then press *Send for approval*.
2. **Owner approval card.** The owner approves, edits or rejects. Only then is an issue created.

The assistant never creates issues. Text you paste is masked before anything is stored. Until a real model is connected (set `SENTINEL_LLM=github` in `.env`), the page uses a demo model that only understands the demo examples.

## Use it as a Claude Code plugin (any project)

1. Install the engine once: `py -m pip install "sentinel[plugin] @ git+https://github.com/pabitrabeherazensar/IntentOS"` (adds `sentinel-mcp`, `sentinel-hook`, `sentinel-init`; make sure the Python Scripts folder is on PATH), then `py -m spacy download en_core_web_sm`.
2. In Claude Code: `/plugin marketplace add pabitrabeherazensar/IntentOS`, then `/plugin install sentinel@intentos`.
3. In your project run `/sentinel:init`. It creates `.sentinel/` with the kill switch **on**. Fill `.sentinel/baseline/` with masked or synthetic data and set `tracker.sandbox_repo`.
4. Use `/sentinel:story <file>` and `/sentinel:bug <run.json> [screenshot] [log]`. Pass **file paths**, not pasted text: files are masked before any model; a hook blocks prompts that contain emails or known names (EXC-8).
5. The owner runs `/sentinel:approve <id>`. Claude Code asks a person every time, and it is blocked while the kill switch is on. The Streamlit owner card remains the stronger approval path.

Tokens stay in `.env` and are read only by the MCP server process; Claude never sees them. A plugin cannot ship permission rules, so never add `approve` to your allow list.

## Run it (no accounts needed)

```
py -m pip install -r requirements.txt
py -m spacy download en_core_web_sm
py -m pip install -e .
py -m pytest -q              # all tests
py -m sentinel.demo          # the 7-step demo, offline model and fake tracker
streamlit run app/card.py    # owner card (shows items queued by a demo run)
```

The offline demo uses a scripted model, so it proves the guardrails and plumbing, not model quality.

## Configure (for your project)

1. Copy `config/projects/demo.yaml` to `config/projects/<project>.yaml`. Set `kill_switch`, `budget` (calls and tokens per run), `thresholds.confidence` (0.70) and `approval_expiry_days` (7).
2. Replace `data/synthetic/` with your baseline in the same shapes: `sow.json` (clauses), `backlog.json`, `sprints.json`, chat threads, and run results (`schemas/run-result.v1.json`). Use masked or synthetic data until the shadow-run consent in rulebook DAT-10 is in place.
3. Copy `.env.example` to `.env` and fill it in. `.env` is git-ignored. Never put tokens in code, prompts or logs.
   - `GITHUB_MODELS_TOKEN`: a GitHub token with access to GitHub Models.
   - `SANDBOX_TRACKER_WRITE_TOKEN`: a token that can write issues to the sandbox repo only.
4. Set `tracker.sandbox_repo` in your project config to a **separate** sandbox repo (`owner/name`). The adapter refuses to write to this repo's own issues.

## Shadow run

Run the pipeline and the card but do not approve anything. Compare what Sentinel proposes with what the team decided. Read `audit/audit.jsonl` (append-only; every input, output, verdict, decision and action). Run `py -m sentinel.eval --live` for classification accuracy on your labelled set.

## Go live

Only after the lead confirms the exceptions in `docs/one-day-build.md`: swap the model behind `sentinel/llm` (Azure OpenAI is a new client class, not a rewrite), add a tracker adapter behind `sentinel/trackers/base.py` for Jira or Azure DevOps, replace the simulated feed behind `sentinel/sources/base.py`, then switch the kill switch off for one project.

## How the guardrails map to code

| Rule | Where |
| --- | --- |
| No approval, no write (ACT-1, AGT-6) | `src/sentinel/executor.py` is the only caller of `create_issue` (a test enforces it) |
| Kill switch (ACT-9) | `guardrails/killswitch.py`, config read on every action |
| Budget and revision cap (CST-2, CST-7) | `guardrails/budget.py` |
| Masking before any model (DAT-2) | `guardrails/masking.py`, `llm/masked.py` |
| Strict schemas, no repair (AGT-1, AGT-4) | `guardrails/schema_check.py`, `schemas/` |
| No citation, no flag (EVD-2) | `agents/verifier.py` (plain code, no model) |
| Duplicates (ACT-6, FMT-7) | dedupe marker checked in the executor |
| Audit (AUD-1, AUD-2) | `guardrails/audit.py` |

## Known limits

- Masking is Presidio with the small spaCy model. It over-masks some words (for example "Safari", "Apple Pay"). Over-masking is the safe direction (EXC-7).
- Evaluation set is 30 synthetic requests, not 120 (EXC-2). Treat accuracy as indicative.
- Duplicate check is an exact dedupe key; similarity matching is not built.
- No live results are recorded in this repo until `py -m sentinel.eval --live` has been run.

## Make this a template

In GitHub: Settings, General, tick **Template repository**. Teams then use "Use this template".
