# IntentOS Sentinel: Implementation Plan

> **Note for the one-day build.** This is the original four-week plan. The one-day build compresses it. Use `one-day-build.md` for the schedule, and keep this file for the epics, risks and decisions. The rules in `rulebook.md` apply unchanged except for the logged exceptions.

Nov 23, 2026

## 1. Plan at a glance

Sentinel is ready to build when the team passes gate P1 at the end of week 1, and weeks 2 to 4 then build, evaluate and demo it on a synthetic project. This plan applies the [Project Rulebook](https://claude.ai/artifact/6ukUjM96zuPDMTggQQWJ51) (version 0.1): spec first, a work board, a credit quote per task, and a gate at every step.

- **Goal:** a working end-to-end MVP. A signal is masked, checked against the contract, shown to an owner on a card, and an approved story or bug lands in a sandbox tracker with an audit entry.

- **Shape:** four weeks. Week 1 plans, week 2 builds a walking skeleton, week 3 builds the real agents, week 4 evaluates and demos.

- **Approvers:** the lead (Pabitra Kumar Behera) and the co-lead (Ganesh Mali) sign the rulebook (G0) and gate P1.

- **Dates:** not set yet. They are decision 10 in section 9, and week 4 follows the poster session date.

- **Data:** synthetic only, and writes go to a sandbox tracker only (DAT-1, ACT-10).

## 2. Ready-to-build criteria (gate P1)

Gate P1 passes only when all ten criteria below are met, and any open item delays the start of week 2 by the same number of days.

| \#  | Criterion                                | Evidence                                                                | Signs off            | Rule          |
|-----|------------------------------------------|-------------------------------------------------------------------------|----------------------|---------------|
| 1   | Rulebook version 1.0 signed              | All seven members have read it, comments are closed, change log updated | Lead, co-lead        | G0            |
| 2   | Ten open decisions closed                | Rulebook section 14 updated with the choices                            | Lead                 | G0            |
| 3   | First ten specs approved                 | Specs in section 5 marked approved                                      | Domain owner         | G1, SDD-1     |
| 4   | A plan note for each epic                | Note uses the fixed headings                                            | Epic leads           | SDD-2         |
| 5   | Work board live                          | Columns exist and week 2 and 3 cards are in Ready                       | Co-lead              | SDD-4         |
| 6   | Every week 2 and 3 task quoted           | Quote filled in, with a budget cap                                      | AI engineer, lead    | CST-1, CST-2  |
| 7   | Schemas committed                        | Version 1.0 in the repo, schema checks run in CI                        | AI engineer          | AGT-1, AGT-3  |
| 8   | Environments ready                       | Every item in section 7 ticked                                          | Integration engineer | DAT-4, ACT-10 |
| 9   | Synthetic dataset v1 and labelling guide | Dataset covers section 8, guide written                                 | Domain owner         | DAT-1, QLT-1  |
| 10  | Roles and backups named                  | Rulebook roles table has names                                          | Lead                 | ROL-5         |

## 3. Week-by-week roadmap

Four weekly phases lead to the demo, and each phase ends at a gate that must pass before the next one starts.

![four-week roadmap · 4 phases, 4 gates](media/roadmap.png)

four-week roadmap · 4 phases, 4 gates

The filled phase and gate are this plan: P1 closes week 1. The skeleton check proves a masked signal can become an approved sandbox write using stub agents. The last gate bundles G3 (80% precision), G4 (fairness) and G6 (demo ready) from the rulebook.

## 4. Work breakdown: ten epics

The build is cut into ten epics, and each epic gets a plan note and a set of small tasks on the work board. Credit quotes are filled in during week 1 (task T-06), so no numbers are given here.

| Epic                              | Goal                                                                                           | Key rules                           | Lead role                                    | Weeks  |
|-----------------------------------|------------------------------------------------------------------------------------------------|-------------------------------------|----------------------------------------------|--------|
| E1 Ingestion and masking          | Read-only intake of chats, mail, tracker events and automation runs, with personal data masked | DAT-2, DAT-3, PRN-3                 | M365 / Graph developer, integration engineer | 2      |
| E2 Context and retrieval          | Load the SOW and backlog, build the context graph and index, return only relevant items        | EVD-1, CST-6                        | AI and data engineer                         | 2 to 3 |
| E3 Analysis agents                | Scope-drift, schedule-risk and dependency agents that return findings with evidence            | AGT-2, EVD-1, EVD-5                 | AI and data engineer                         | 3      |
| E4 Story and bug agent            | Draft stories and bugs in Given / When / Then from discussion and automation results           | FMT-1 to FMT-9, EVD-8               | AI engineer, integration engineer            | 3      |
| E5 Verifier and orchestrator      | Block unverifiable findings, rank the rest, cap revision loops                                 | EVD-3, EVD-4, EVD-6, CST-7          | AI and data engineer                         | 3      |
| E6 Decision card                  | Teams card where the owner approves, edits or rejects                                          | ACT-1, ACT-4, ACT-5, ROL-1          | M365 / Graph developer, UX and demo owner    | 3      |
| E7 Action executor and audit      | Tier rules, idempotent writes, duplicate check, kill switch, append-only log                   | ACT-1 to ACT-11, AUD-1 to AUD-5     | Integration engineer                         | 2 to 4 |
| E8 Synthetic data and evaluation  | Dataset, labelled test set, evaluation harness, bias slices                                    | DAT-1, QLT-1 to QLT-5, RAI-3, RAI-4 | Domain owner, AI engineer                    | 1 to 4 |
| E9 Guardrail modules and platform | Schema checks, labels, redaction wrapper, budget cap, model routing, CI                        | AGT-1 to AGT-6, CST-2 to CST-9      | Lead, AI engineer                            | 1 to 2 |
| E10 Demo and poster readiness     | End-to-end run, demo script, poster figures marked Measured or Estimated                       | QLT gate G6                         | Lead, UX and demo owner                      | 4      |

Two epics carry most of the credit risk. E5 calls a model on every finding, and E3 runs on every new signal, so both use the cost rules first (CST-4, CST-5, CST-8).

## 5. First specs for approval

Ten draft specs cover the walking skeleton and the main guardrails, and no planning starts on one until the domain owner approves it (SDD-1). They are drafts, so change any line before approving.

| Spec                                  | Given                                                            | When                                     | Then                                                                                                                                        | Rules                      |
|---------------------------------------|------------------------------------------------------------------|------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------|----------------------------|
| SPEC-01 Mask before the model         | A Teams message that contains a name and an email address        | The message is ingested                  | The stored text and every model input hold masked tokens, and no raw name or email                                                          | DAT-2, DAT-8               |
| SPEC-02 Block an unverifiable finding | A finding that cites a clause that does not exist                | The verifier runs                        | The finding is rejected, logged with a reason, and never shown to the owner                                                                 | EVD-2, EVD-3, AUD-4        |
| SPEC-03 Classify against the SOW      | A request for single sign-on and an SOW that does not include it | The scope-drift agent runs               | The finding is new scope, cites the SOW clause it compared with, and carries a confidence                                                   | AGT-2, EVD-1               |
| SPEC-04 Impact with inputs            | A new-scope finding and the sprint history                       | The schedule-risk agent runs             | The impact in days comes with the comparable items used, and the verifier can recompute it                                                  | EVD-3, EVD-5               |
| SPEC-05 Approval creates a story      | An approved story draft                                          | The owner chooses approve on the card    | Exactly one story is created in the sandbox, labelled AI-generated, with its source link                                                    | ACT-1, ACT-6, FMT-3, FMT-5 |
| SPEC-06 No approval, no write         | A draft with no recorded approval                                | The executor is asked to create it       | Nothing is written and the attempt is logged                                                                                                | ACT-1, AUD-2               |
| SPEC-07 Bug from automation           | A failed automation run with a screenshot and a log              | The story and bug agent runs             | A bug draft in Given / When / Then holds steps, expected and actual result, screenshot, log link and spec reference, and waits for approval | FMT-4, FMT-6, EVD-8        |
| SPEC-08 No duplicate bug              | An open bug with the same dedupe key                             | A new draft with that key is approved    | No second bug is created, and the owner is shown the existing one                                                                           | ACT-7, FMT-7               |
| SPEC-09 Kill switch                   | A project whose kill switch is on                                | Any Tier 1 or Tier 2 action is requested | The action is blocked and logged                                                                                                            | ACT-9                      |
| SPEC-10 Budget cap pause              | A run that has reached its credit cap                            | The next model call is requested         | The run pauses and asks a person before it continues                                                                                        | CST-2                      |

## 6. Week 1 task list

Thirteen tasks close the ten criteria in section 2. Sizes are proposed: S is half a day or less, M is one day, L is two days.

| ID   | Task                                                     | Role                                 | Size | Rules                | Output                               |
|------|----------------------------------------------------------|--------------------------------------|------|----------------------|--------------------------------------|
| T-01 | Read the rulebook and send comments                      | All members                          | S    | G0                   | Comments logged                      |
| T-02 | Close the ten open decisions                             | Lead, co-lead                        | M    | G0                   | Rulebook section 14 updated          |
| T-03 | Review and approve the ten first specs                   | Domain owner                         | M    | G1, SDD-1            | Specs marked approved                |
| T-04 | Write a plan note for each epic                          | Epic leads                           | L    | SDD-2                | Ten plan notes                       |
| T-05 | Create the work board, labels and card template          | Co-lead                              | S    | SDD-4                | Board with columns from the rulebook |
| T-06 | Quote every week 2 and 3 task and set caps               | AI engineer, lead                    | M    | CST-1, CST-2         | Filled quote per task                |
| T-07 | Commit schemas and templates, add schema checks to CI    | AI engineer                          | M    | AGT-1, AGT-3, FMT-1  | Schemas v1.0 in the repo             |
| T-08 | Set up the repo, branch naming and pull request template | Integration engineer                 | S    | SDD-6                | Repo with PR template linking a spec |
| T-09 | Set up the environments in section 7                     | Integration engineer, M365 developer | L    | DAT-4, DAT-7, ACT-10 | Section 7 all ticked                 |
| T-10 | Write the dataset spec and generate dataset v1           | Domain owner, AI engineer            | L    | DAT-1                | Dataset v1 in the repo               |
| T-11 | Write the labelling guide and label the first batch      | Domain owner                         | M    | QLT-1                | Guide and first labelled set         |
| T-12 | Name roles and backups                                   | Lead                                 | S    | ROL-5                | Rulebook roles table filled          |
| T-13 | Run the gate P1 review                                   | Lead, co-lead                        | S    | G0, G1               | Signed gate record                   |

T-06 depends on T-04, because a task cannot be quoted before it is planned. T-07 and T-09 must finish before any week 2 card moves to In progress.

## 7. Environment and access setup

Eleven items must be ready before week 2, and the integration engineer owns the checklist (task T-09).

- [ ] **Git repo with CI**: runs schema checks, lint and the evaluation set. Owner: integration engineer. Rules: AGT-1, SDD-9.

- [ ] **Sandbox Jira or ADO project**: write access for the executor only. Owner: integration engineer. Rules: ACT-10, DAT-6.

- [ ] **Azure OpenAI deployment in the Zensar tenant**: with a spend cap. Owner: AI engineer. Rules: DAT-4, CST-2.

- [ ] **Azure AI Search index**: for the baseline and backlog. Owner: AI engineer. Rule: CST-6.

- [ ] **Presidio masking**: service or library for ingestion. Owner: M365 developer. Rule: DAT-2.

- [ ] **Secrets vault**: tokens and keys for every connector. Owner: integration engineer. Rule: DAT-7.

- [ ] **Teams test channel with Adaptive Cards, or a simulated chat feed** (decision 1). Owner: M365 developer. Rule: DAT-1.

- [ ] **Sample automation runs with screenshots and logs** (decision 4). Owner: integration engineer. Rule: EVD-8.

- [ ] **Append-only store for the audit log**. Owner: integration engineer. Rule: AUD-1.

- [ ] **Prompts and schemas folder**: versioned in the repo. Owner: AI engineer. Rule: SDD-9.

- [ ] **Work board** with the rulebook columns. Owner: co-lead. Rule: SDD-4.

Jira and ADO name some fields differently, so the integration engineer agrees the story and bug field list with each tracker owner before the connector is written.

## 8. Synthetic data and evaluation plan

The MVP is judged on a generated project and a labelled test set of 120 requests, and every result is reported as measured on synthetic data. All sizes below are proposed starting points, and closing decision 8 confirms them.

| Dataset part          | Content                                                                                            | Proposed size                       | Owner                |
|-----------------------|----------------------------------------------------------------------------------------------------|-------------------------------------|----------------------|
| SOW                   | Clauses with explicit inclusions and exclusions, so scope can be checked                           | 25 to 30 clauses                    | Domain owner         |
| Backlog               | Stories with estimates and statuses, linked to SOW clauses                                         | 40 stories                          | Domain owner         |
| Sprint history        | Velocity and cycle times for comparable items                                                      | 6 sprints                           | AI engineer          |
| Chat and mail threads | Requests that are in scope, a clarification, or new scope, plus chit-chat, in mixed writing styles | 120 labelled requests, 40 per class | Domain owner         |
| Automation runs       | Failed and passed runs, with screenshots and logs                                                  | 20 failed runs, 10 passed           | Integration engineer |
| Holdout set           | A part of the labelled requests never used to tune prompts                                         | 40 of the 120                       | AI engineer          |

**How the test set is labelled.** The domain owner and a second person label every request, and disagreements are settled before use (QLT-1). The holdout is never used for tuning (QLT-3).

**What is measured each run.** Precision and recall of findings, owner accept rate, time from request to decision, share of stories and bugs approved with minimal edits, and credits per approved story and bug (QLT-4, CST-10). Precision and recall are also cut by writing style and by team (RAI-3).

**What counts as a pass.** At least 80% precision on the holdout (G3) and no bias alert (G4). Poster figures are marked Measured only when they come from a run like this one, and Estimated otherwise.

## 9. Decisions to close, with suggested defaults

Each of the ten open decisions from the rulebook has a suggested default, so the team can approve quickly or change it. All ten are due by the end of day 2 of week 1, because the specs, quotes and environments depend on them.

| \#  | Decision                                 | Suggested default                                                                                            | Why                                                                                      |
|-----|------------------------------------------|--------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------|
| 1   | Teams and Graph in the demo              | Simulated chat feed for the MVP, with ingestion built behind a source interface so real Graph can replace it | No client data and no tenant approval needed (DAT-1)                                     |
| 2   | Orchestration framework                  | LangGraph                                                                                                    | The brief says the team already has LangGraph, RAG and MCP work to build on              |
| 3   | First sandbox tracker                    | The one the team can get access to first, with the tracker kept behind an adapter                            | The second tracker (Marsh on ADO, Assurant on Jira) then becomes configuration           |
| 4   | Automation tool and result format        | Saved sample runs as JSON plus screenshots, in a result format defined now                                   | The MVP needs no live test tool, and any tool can export to the format later             |
| 5   | Who plays the owner in the demo          | The domain owner                                                                                             | The lead stays the builder and approver of the rulebook, so ROL-2 is easy to follow      |
| 6   | Retention for masked text and audit logs | Delete masked text after the demo, keep the audit log for the life of the project                            | The data is synthetic, and a real policy needs security and legal input before any pilot |
| 7   | Starting thresholds                      | Confidence 0.70 (EVD-6) and approval expiry of 7 days (ACT-8)                                                | Tune on the tuning set in week 3, never on the holdout                                   |
| 8   | Test set size and balance                | 120 labelled requests, 40 per class, 40 held out                                                             | Section 8 explains the split                                                             |
| 9   | Credit budget and model tiers            | A cap per task from its quote, and a run total of the quotes plus a 20% buffer                               | Quotes come from T-06, and the buffer is a proposed margin                               |
| 10  | Week-by-week dates                       | Week 1 starts when G0 is signed, and week 4 is set from the poster session date                              | Dates are fixed at the first planning meeting                                            |

## 10. Roles, cadence and reporting

The team stands up daily, reviews the board mid-week, and holds a gate review and one-page report every Friday. The roles are the ones in the rulebook, and names are still to assign (task T-12).

| Rhythm                | What happens                                                         | Who           | Rule         |
|-----------------------|----------------------------------------------------------------------|---------------|--------------|
| Daily, 15 minutes     | Each person says what moves on their cards and what blocks them      | All members   | SDD-3        |
| Mid-week board review | Check cards against the quotes, move blocked cards, spot scope creep | Lead, co-lead | CST-1, AUD-8 |
| Friday gate review    | Check the gate for the week and demo what runs                       | All members   | QLT          |
| Rulebook change       | Any rule change goes through the lead, with a note in the change log | Lead, co-lead | AUD-6, AUD-7 |

**Weekly one-page report.** Gates passed and open, cards done against planned, credits used against quoted, precision and recall on the tuning set from week 3, new risks, and decisions needed. The report states each figure as Measured or Estimated.

**Who covers whom.** Each role has a named backup before gate P1 (ROL-5), and a card is never in progress for more than one working day without a note (SDD-3).

## 11. Risks and mitigations

The biggest risk is that results on a generated project look better than they would on a real one, so every figure stays labelled as measured on synthetic data. Likelihood and impact ratings are my judgement, and the team should adjust them.

| \#  | Risk                                                             | Likelihood | Impact | Mitigation                                                                                                            | Owner                |
|-----|------------------------------------------------------------------|------------|--------|-----------------------------------------------------------------------------------------------------------------------|----------------------|
| 1   | Synthetic data is too easy, so precision looks better than it is | High       | High   | Include hard and ambiguous requests, label with two people, keep a holdout, and say the results are on synthetic data | Domain owner         |
| 2   | Teams or Graph access is delayed                                 | Medium     | Medium | Use the simulated chat feed behind the source interface (decision 1)                                                  | M365 developer       |
| 3   | The verifier drops good findings or lets weak ones through       | Medium     | High   | Tune the threshold on the tuning set and track the drop rate each week                                                | AI engineer          |
| 4   | Credits run over the quotes                                      | Medium     | Medium | Quotes and caps per task, the 2-round loop cap, small model for routine steps, pause at the cap                       | Lead                 |
| 5   | Jira and ADO fields do not match the templates                   | Medium     | Medium | Keep a tracker adapter, and agree the field list with each tracker owner                                              | Integration engineer |
| 6   | Team members are pulled to other accounts                        | High       | Medium | Tasks of one day or less, named backups, a capacity check at each Friday review                                       | Lead, co-lead        |
| 7   | Screenshots carry personal or client data                        | Low        | High   | Masking step before attach (FMT-8), and synthetic apps in the sample runs                                             | Integration engineer |
| 8   | Scope grows during the build                                     | Medium     | Medium | Rulebook change control (AUD-6, AUD-8), and the out-of-scope list in the rulebook                                     | Lead                 |
| 9   | The automation tool is not chosen in time                        | Medium     | Low    | Define the result format now and use saved sample runs (decision 4)                                                   | Integration engineer |
| 10  | Estimates are presented as results                               | Medium     | High   | Mark every figure Measured or Estimated, and review the poster at gate G6                                             | Lead                 |
