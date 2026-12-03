# One-day build

This compresses the original four-week plan (removed on 2026-12-02; see git history) into one working day. Protect the skeleton first. If time runs out, cut from P2, never from P0.

## Goal

An end-to-end run on a synthetic project: a masked chat thread becomes a verified finding or story draft, the owner approves it on a card, and one labelled issue appears in a sandbox GitHub repo. A failed automation run becomes a bug with screenshot and evidence the same way. Everything is logged.

## Priorities

| Priority | What | Specs |
| --- | --- | --- |
| P0 | Guardrails, masking, scope-drift finding, verifier, story and bug drafts, executor with approval gate, duplicate check, kill switch, budget cap, owner card, audit log | SPEC-01, 02, 03, 05, 06, 07, 08, 09, 10, 11 |
| P1 | Evaluation on the small labelled set, README for other teams, template repository setting | none (see hour 8) |
| P2 | Schedule-risk agent, dependency agent, bias slices, second tracker adapter, real Teams or Graph, vector index | SPEC-04 |

## Hour plan

| Hour | Build | Specs |
| --- | --- | --- |
| 1 | Repo scaffold, config, schema checks in CI, fake LLM and fake tracker, audit log, kill switch, budget wrapper | SPEC-06, 09, 10 |
| 2 | Synthetic data: SOW, backlog, labelled requests, sprints, a few failed automation runs with screenshots | none |
| 3 | Simulated feed, masking, baseline loader, BM25 retrieval | SPEC-01 |
| 4 | Scope-drift agent, verifier, orchestrator, LangGraph wiring | SPEC-03, 02 |
| 5 | Story from discussion, bug from automation | SPEC-11, 07 |
| 6 | Executor with the GitHub Issues adapter, duplicate check | SPEC-05, 08 |
| 7 | Streamlit owner card: approve, edit, reject, with evidence shown | none |
| 8 | Run on the labelled set, record results, demo run, README | none |

## Synthetic data sizes (reduced for one day)

| Part | Size |
| --- | --- |
| SOW | 15 clauses, with explicit inclusions and exclusions |
| Backlog | 20 stories linked to clauses |
| Labelled requests | 30 (10 in scope, 10 clarification, 10 new scope), mixed writing styles, 10 of them held out |
| Sprint history | 6 sprints |
| Automation runs | 8 failed and 4 passed, using `schemas/run-result.v1.json` |

## Exceptions to log (rulebook AUD-7)

Each needs a reason, an approver and an end date. The approver is the lead, to confirm. Record the confirmation here.

| ID | Rule | Exception | Reason | Approver | Ends |
| --- | --- | --- | --- | --- | --- |
| EXC-1 | DAT-4 | Models are GitHub Models, not the Zensar Azure tenant | Free, and the data is synthetic | Lead (to confirm) | Before any non-synthetic data |
| EXC-2 | QLT-5, decision 8 | Test set of 30, not 120 | One-day build | Lead (to confirm) | When a full evaluation is run |
| EXC-3 | ACT-10 | Sandbox tracker is a GitHub repo's issues, not Jira or ADO | No Jira or ADO account, and the goal is free tooling | Lead (to confirm) | When a Jira or ADO adapter is added |
| EXC-4 | DAT-3, DAT-5 | Simulated feed, so no Entra ID permissions or channel opt-in in the demo | No tenant access needed for a synthetic demo | Lead (to confirm) | When a Graph connector is added |
| EXC-5 | EVD-5 | If SPEC-04 is skipped, the card shows no impact estimate | Schedule-risk agent deferred | Lead (to confirm) | N/A: SPEC-04 was built, so this exception is not used |
| EXC-6 | CLAUDE.md workflow | All specs built in one session, one branch per spec, instead of a fresh session per spec | Owner asked for the whole project in one day | Owner of this build (lead to confirm) | End of the one-day build |
| EXC-7 | DAT-2 (quality, not a breach) | The Presidio name model over-masks some words (for example Safari and Apple Pay become PERSON) | Over-masking is the safe direction; recorded so the eval is read with it in mind | Lead (to confirm) | When masking is tuned |
| EXC-8 | DAT-2 (proposed, residual risk) | Inside Claude Code, text a user types reaches Claude's model before Sentinel can mask it. Mitigation: a prompt hook blocks emails, client names and known team names, and the commands take file paths, which the MCP server masks before any model. A name not on the deny list still gets through | Hooks can block a prompt but cannot rewrite it, so masking at the prompt is not possible | Lead (to confirm before any non-synthetic data) | Before real client data is used |
| EXC-9 | DAT-7 (proposed) | The Microsoft sign-in token cache is a git-ignored local file under `.sentinel/audit/`, owner-only permissions where the OS allows, not a vault | A vault is not available to a local plugin; the cache holds a refresh token for read-only delegated scopes | Lead (to confirm) | Before the plugin runs on shared machines |
| EXC-10 | DAT-9 (proposed) | Screenshots attached to a bug are not masked, because there is no image redaction. Default: only the masked log is attached. `evidence.attach_screenshots: true` attaches screenshots and is recorded in the audit log as an attestation that the test environment shows no personal data | Masking images needs OCR and redaction, which is a separate spec | Lead (to confirm) | When image redaction exists |
| EXC-11 | CLAUDE.md workflow | SPEC-15 was built on the SPEC-14 branch (`sentinel/spec-14-teams-outlook`), not its own branch | Owner asked to keep all the code in the same branch | Owner of this build (lead to confirm) | At merge |

## Rulebook decisions, closed for today

| # | Decision | Choice |
| --- | --- | --- |
| 1 | Teams and Graph | Simulated feed behind a source interface |
| 2 | Framework | LangGraph |
| 3 | First tracker | Sandbox GitHub repo issues, behind a tracker adapter |
| 4 | Automation tool and result format | Saved runs in `schemas/run-result.v1.json`, produced with Playwright on a synthetic page |
| 5 | Owner in the demo | A team member (the domain owner) |
| 6 | Retention | Delete masked text after the demo. Keep the audit log for the project |
| 7 | Thresholds | Confidence 0.70, approval expiry 7 days |
| 8 | Test set | 30 requests (see EXC-2) |
| 9 | Credit budget | A cap per run in config, and a pause at the cap |
| 10 | Dates | One day |

## Demo script

1. Start the owner card (`streamlit run app/card.py`).
2. Show a chat thread with a name and an email, and the masked version stored.
3. A request for single sign-on becomes a new-scope finding that cites its SOW clause.
4. Approve a story. One labelled issue appears in the sandbox repo.
5. Show a failed automation run become a bug with screenshot and log. Approve it.
6. Approve the same bug again. No second issue is created.
7. Turn the kill switch on. The next action is blocked.
8. Open the audit log and trace one issue back to its source.

## Done checklist

- [x] P0 specs pass their tests (SPEC-01 to 11 including SPEC-04; `pytest -q`)
- [x] Demo script runs end to end offline (`python -m sentinel.demo`). Live run (`--live`) is pending the sandbox repo and tokens in `.env`
- [ ] Results from the 30-request set are recorded (pending: needs `python -m sentinel.eval --live`; no live figures exist yet)
- [ ] Poster figures are marked Measured only if they come from this run, otherwise Estimated
- [ ] Exceptions above are confirmed by the lead
- [ ] The repo is marked as a template repository, with a README: configure, shadow run, go live

## Added after the one-day scope

- SPEC-12 (chat assistant for PM, PO and BA) was added at the owner's request on 2026-11-30 and approved with its plan. It drafts only; the owner card still approves.
- SPEC-13 (Sentinel as a Claude Code plugin) was added at the owner's request on 2026-12-02 and approved with its plan. The plugin drafts and queues; `approve` asks a person every time and is blocked by the kill switch. Proposed exception EXC-8 records the DAT-2 residual risk for the lead.
- On 2026-12-02 the owner chose to keep only what the plugin needs. Removed: the Streamlit pages (`app/`), `Start-Sentinel.cmd`, the demo and eval runners, the synthetic-data generator scripts and their tests. Kept: the engine, guardrails, tracker adapters, schemas, the synthetic baseline (test fixtures and the offline model) and all docs. The owner approves through `/sentinel:approve`. Everything removed is in git history.
- SPEC-14 (Teams channels and a shared mailbox as read-only sources) was added at the owner's request on 2026-12-03 and approved with its plan. Built and tested offline against a fake Graph; not yet verified against a real tenant. Real data still needs DAT-10 consent and the lead's confirmation of EXC-8 and EXC-9.
- SPEC-15 (CI/CD failed runs become bugs with attached evidence) was added at the owner's request on 2026-12-03 and approved with its plan. Reads GitHub Actions, Azure DevOps, Jenkins or a drop folder (JUnit XML + screenshots), read-only; evidence goes to an evidence branch of the sandbox repo and is linked from a comment, by the executor only. Built against API documentation with fake HTTP; not yet verified against real CI systems. Proposed exceptions EXC-10 and EXC-11.
