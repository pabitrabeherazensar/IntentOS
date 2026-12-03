# IntentOS Sentinel

Sentinel watches project inputs (team chat, failed automation runs), checks each item against the contracted baseline (SOW and backlog), and proposes stories, bugs and scope decisions. **An owner approves before anything is created.** This repo is a demo and a template for other teams. It uses synthetic data only.

## Use it as a Claude Code plugin (any project)

Testing on a live project? Follow [TESTING.md](TESTING.md): what to collect first, the steps in order, and what to expect.

1. Install the engine once: `py -m pip install "sentinel[plugin] @ git+https://github.com/pabitrabeherazensar/IntentOS"` (adds `sentinel-mcp`, `sentinel-hook`, `sentinel-init`; make sure the Python Scripts folder is on PATH), then `py -m spacy download en_core_web_sm`.
2. In Claude Code: `/plugin marketplace add pabitrabeherazensar/IntentOS`, then `/plugin install sentinel@intentos`.
3. In your project run `/sentinel:init`. It creates `.sentinel/` with the kill switch **on**. Fill `.sentinel/baseline/` with masked or synthetic data and set `tracker.sandbox_repo`.
4. Use `/sentinel:story <file>` and `/sentinel:bug <run.json> [screenshot] [log]`. Pass **file paths**, not pasted text: files are masked before any model; a hook blocks prompts that contain emails or known names (EXC-8).
5. The owner runs `/sentinel:approve <id>`. Claude Code asks a person every time, and it is blocked while the kill switch is on.

Tokens stay in `.env` and are read only by the MCP server process; Claude never sees them. A plugin cannot ship permission rules, so never add `approve` to your allow list.

## Connect Teams and Outlook (read-only)

Sentinel reads **opted-in Teams channels** and **one shared project mailbox**, with your own Microsoft sign-in (delegated, read-only). It never reads 1:1 chats or personal mailboxes (DAT-3), never writes to Microsoft 365 (DAT-6), and masks everything before any model. There is **no client secret** to manage.

**What the tenant admin sets up once**
1. Entra ID, App registrations, New registration (single tenant). Under Authentication, set **Allow public client flows** to Yes.
2. API permissions, Microsoft Graph, **Delegated**: `User.Read`, `Team.ReadBasic.All`, `Channel.ReadBasic.All`, `ChannelMessage.Read.All`, `Mail.Read.Shared`. Grant **admin consent**.
3. Give the test user: membership of each opted-in team, and access to the shared mailbox.

**IDs and access you need to collect**
- Tenant ID and Application (client) ID of the app registration.
- For each channel: team ID and channel ID. `sentinel-graph-check` lists them.
- The shared mailbox address and folder (default `Inbox`).
- Written consent to read that data (DAT-10), and the lead's confirmation of EXC-8 and EXC-9 in `docs/one-day-build.md`.

**Then, from your project folder**
1. Edit `sources:` in `.sentinel/config/project.yaml`: tenant_id, client_id, `teams`, `mail`, and set `enabled: true`.
2. `sentinel-graph-login` and follow the device-code prompt in the terminal (once).
3. `sentinel-graph-check`. Every source must say OK. A 403 means consent or membership is missing; a 404 means a wrong ID.
4. In Claude Code run `/sentinel:sync`. It drafts only. Then `submit_draft` and the owner's `/sentinel:approve` as before.

Limits: the first live run may need small fixes because this was built against the Graph documentation, not a real tenant. Attachments (docx, pdf, xlsx), chats and push notifications are not supported. Each sync handles at most `max_threads` new threads and stops at the budget cap.

## Connect CI/CD (failed runs become bugs with evidence)

Sentinel reads failed automated test runs from **GitHub Actions, Azure DevOps, Jenkins or a drop folder**, read-only, and drafts a bug for each failed test. After the owner approves, the issue is created and the **masked log is stored with it** and linked in a comment.

**What your pipeline must do:** publish one artifact (default name `test-results`) that contains the **JUnit XML** and the **screenshots**. Name a screenshot after the test, or print `[[ATTACHMENT|file.png]]` in the test output. A failed test with no screenshot or no log is reported as needing evidence and is not drafted.

**Setup** (`.sentinel/config/project.yaml`, block `ci:`): set `enabled: true`, pick `provider`, and fill that provider's names (repo and workflow; organization, project and pipeline id; Jenkins url and job; or a folder path). Put a **read-only** token in `.env` as `SENTINEL_CI_TOKEN` (Jenkins also `SENTINEL_CI_USER`). Never put it in the config.

**Try it:** `sentinel-ci-check` lists recent failed runs with counts only (no log text). Then in Claude Code run `/sentinel:ci`, send drafts for approval, and the owner runs `/sentinel:approve <id>`.

**Evidence rules:** only the executor stores evidence, after approval. GitHub has no upload for issue attachments, so files go to a `sentinel-evidence` branch of the **sandbox repo** (keep it private) and are linked from a comment. **Screenshots are off by default** because they cannot be masked yet (EXC-10); set `evidence.attach_screenshots: true` only if your tests show no personal data. A failed upload never loses the issue.

Limits: built against the public API documentation with fake HTTP, not yet verified on real systems. JUnit has no steps or expectations, so Sentinel infers them from what the tests print and bug quality depends on that. Polling only (no webhooks), no image redaction, no Jira or Azure Boards as the bug tracker.

## Develop and test

```
py -m pip install -r requirements.txt
py -m spacy download en_core_web_sm
py -m pip install -e .
py -m pytest -q              # all tests
```

Until a real model is connected the plugin uses a scripted model that only understands the synthetic demo examples.

## Configure (for your project)

1. Copy `config/projects/demo.yaml` to `config/projects/<project>.yaml`. Set `kill_switch`, `budget` (calls and tokens per run), `thresholds.confidence` (0.70) and `approval_expiry_days` (7).
2. Replace `data/synthetic/` with your baseline in the same shapes: `sow.json` (clauses), `backlog.json`, `sprints.json`, chat threads, and run results (`schemas/run-result.v1.json`). Use masked or synthetic data until the shadow-run consent in rulebook DAT-10 is in place.
3. Copy `.env.example` to `.env` and fill it in. `.env` is git-ignored. Never put tokens in code, prompts or logs.
   - `GITHUB_MODELS_TOKEN`: a GitHub token with access to GitHub Models.
   - `SANDBOX_TRACKER_WRITE_TOKEN`: a token that can write issues to the sandbox repo only.
4. Set `tracker.sandbox_repo` in your project config to a **separate** sandbox repo (`owner/name`). The adapter refuses to write to this repo's own issues.

## Shadow run

Draft items but do not approve anything. Compare what Sentinel proposes with what the team decided. Read `audit/audit.jsonl` (append-only; every input, output, verdict, decision and action).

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
- No live-model accuracy has been measured. The evaluation runner was removed with the demo; it is in git history.

## Make this a template

In GitHub: Settings, General, tick **Template repository**. Teams then use "Use this template".
