# IntentOS Sentinel: Project Rulebook

Nov 23, 2026

## 1. Purpose and how to use this rulebook

This rulebook fixes the rules that every agent, prompt, integration and team member follows before build work starts. The plan phase takes it as its input.

**Who it is for.** The seven team members, the reviewers at the poster session, and any account team that adopts Sentinel later.

**How rules are written.** Each rule has an ID (area code plus number, for example EVD-2). MUST means required. SHOULD means expected unless an exception is logged. MAY means optional.

**Where each rule came from.** Every rule carries one source tag:

| Tag      | Meaning                                                                   |
|----------|---------------------------------------------------------------------------|
| Proposal | Taken from the IntentOS Sentinel proposal doc                             |
| Team     | A requirement the team gave for stories, bugs and spec-driven development |
| Proposed | Suggested in this rulebook. Confirm it before it binds the team           |

**How each rule is enforced.** Code means a shared guardrail module blocks the violation. Eval means a test or evaluation set catches it. Review means a person checks it at a gate.

| Code | Area                                   | Section |
|------|----------------------------------------|---------|
| PRN  | Principles                             | 2       |
| ROL  | Roles and decision rights              | 3       |
| AGT  | Agent contract                         | 4       |
| ACT  | Actions and approval                   | 5       |
| EVD  | Evidence and verification              | 6       |
| FMT  | Story and bug format                   | 7       |
| DAT  | Data, privacy and security             | 8       |
| RAI  | Responsible AI                         | 9       |
| SDD  | Spec-driven development and work board | 10      |
| QLT  | Quality gates                          | 11      |
| CST  | Cost and credits                       | 12      |
| AUD  | Audit and change control               | 13      |

## 2. Scope and guiding principles

Sentinel listens to project sources, checks each item against the contracted baseline, and proposes stories, bugs and scope decisions that an owner approves before anything is created or changed.

**In scope**

- Scope-drift detection from Teams chats, Outlook mail, Jira / ADO, the SOW and trackers

- Stories created from team discussions, after owner approval

- Bugs created from automation findings, with screenshots and evidence, after owner approval

- Schedule-impact estimate and dependency flags for each finding

- A Teams decision card, an audit log, and an evaluation set

- A working MVP on a synthetic project, writing only to a Jira / ADO sandbox

**Out of scope for now**

- Real client data

- Writing to live Jira / ADO projects

- Any automatic change to dates, scope or assignments

- Scoring or ranking individual people

- Estimation of stories, and a production permissions rollout

| ID    | Principle               | What it means in practice                                                 | Source   |
|-------|-------------------------|---------------------------------------------------------------------------|----------|
| PRN-1 | A human decides         | Nothing is created or changed until the owner approves it                 | Proposal |
| PRN-2 | No evidence, no flag    | A finding without a citation or evidence is never shown                   | Proposal |
| PRN-3 | Read-only by default    | Ingestion only reads. Writes happen only through the approved action path | Proposal |
| PRN-4 | Flag work, never people | Findings attach to work items and requests, not to individuals            | Proposal |
| PRN-5 | Spec first              | The approved story is the spec that planning, code and tests build to     | Team     |
| PRN-6 | Everything is logged    | Every input, output, verdict, decision and action is recorded             | Proposal |
| PRN-7 | Spend on purpose        | Work is planned, quoted and capped before agents run                      | Team     |

## 3. Roles and decision rights

Every decision in this rulebook has a named role. The lead and co-lead settle anything the roles below cannot.

| Role                                | Responsibility                                                         | Assigned to          |
|-------------------------------------|------------------------------------------------------------------------|----------------------|
| Lead and solution architect         | Architecture, agent design, rulebook owner, final call on rule changes | Pabitra Kumar Behera |
| Co-lead                             | Backup approver for rule changes and gate sign-offs                    | Ganesh Mali          |
| Delivery / PMO domain owner         | Baseline data, PM validation, labels the test set                      | To assign            |
| M365 / Graph developer              | Teams, Outlook and Graph connectors, the decision card                 | To assign            |
| AI and data engineer                | Context graph, retrieval, agents, evaluation set                       | To assign            |
| Integration and automation engineer | Jira / ADO connectors, automation results, bug evidence                | To assign            |
| UX and demo owner                   | Decision-card design, demo storyboard                                  | To assign            |

**Owner** in this rulebook means the person who approves stories, bugs and scope decisions. In a real project this is the PM or delivery manager. In the demo a team member plays the owner.

| ID    | Rule                                                                             | Source   | Enforced by |
|-------|----------------------------------------------------------------------------------|----------|-------------|
| ROL-1 | Only the owner approves, edits or rejects a story, bug or scope decision         | Proposal | Code        |
| ROL-2 | A team member MUST NOT approve a draft in a project where they are not the owner | Proposed | Review      |
| ROL-3 | A rulebook change needs the lead, or the co-lead in the lead's absence           | Proposed | Review      |
| ROL-4 | Turning on Tier 2 actions for an account needs that account's owner and the lead | Proposed | Review      |
| ROL-5 | Every role has a named backup before the plan phase ends                         | Proposed | Review      |

The roles come from the team table in the Sentinel proposal. The integration and automation engineer is added for the new bug-from-automation work. Replace "To assign" with names at the first planning meeting.

## 4. Agent contract

Every agent reads and writes JSON that matches a versioned schema, and no agent acts on free text. This lets the team build agents in parallel and replace any one of them.

| ID    | Rule                                                                                                           | Source   | Enforced by |
|-------|----------------------------------------------------------------------------------------------------------------|----------|-------------|
| AGT-1 | All agent input and output MUST validate against a schema. Invalid output is rejected, never repaired silently | Proposal | Code        |
| AGT-2 | Structured outputs carry mandatory evidence fields (source reference, baseline reference, confidence)          | Proposal | Code        |
| AGT-3 | Each schema has a version. A breaking change raises the major version and needs a rulebook change              | Proposed | Review      |
| AGT-4 | Unknown fields are rejected, so agents cannot pass hidden data to each other                                   | Proposed | Code        |
| AGT-5 | Each agent has one job. An agent MUST NOT call tools outside its list below                                    | Proposed | Code        |
| AGT-6 | Only the action executor may write to Jira, ADO or Teams                                                       | Proposal | Code        |

**Agent responsibilities**

| Agent           | Takes in                                               | Produces                                      | Must not                                       |
|-----------------|--------------------------------------------------------|-----------------------------------------------|------------------------------------------------|
| Ingestion       | Teams, Outlook, Jira / ADO events, automation runs     | Masked signal records                         | Send raw text to a model, or read 1:1 chats    |
| Context         | A signal, the baseline                                 | Matching SOW clauses and backlog items        | Invent a clause that is not in the baseline    |
| Scope-drift     | Signal plus matches                                    | Finding: in scope, clarification or new scope | Give a finding without a citation              |
| Schedule-risk   | A finding, velocity history                            | Impact in days with its inputs                | Give an impact it cannot recompute             |
| Dependency      | A finding, backlog                                     | Handoffs with no ticket or owner              | Reassign work                                  |
| Story and bug   | Approved findings, team discussion, automation results | Story or bug draft in Given / When / Then     | Create anything in a tracker                   |
| Verifier        | Any finding or draft                                   | Pass or reject, with the reason               | Judge anything beyond citation and calculation |
| Orchestrator    | All findings                                           | Ranked list for the decision card             | Hide a rejected finding from the log           |
| Action executor | Owner-approved items                                   | Tracker writes and log entries                | Act on an item without a recorded approval     |

**Finding schema (version 1)**

```json
{
  "schema_version": "1.0",
  "finding_id": "F-0001",
  "project_id": "P-demo-01",
  "type": "scope_drift | schedule_risk | dependency",
  "source_ref": "teams:thread/abc123#msg7",
  "baseline_refs": ["SOW:4.2", "JIRA:DEMO-31"],
  "classification": "in_scope | clarification | new_scope",
  "impact_days": { "value": 3, "method": "velocity_comparable", "inputs": ["DEMO-12", "DEMO-19"] },
  "confidence": 0.82,
  "evidence": ["quote_hash:9f2c", "clause:SOW:4.2"],
  "verifier": { "verdict": "pass | reject", "reason": "citation_ok" },
  "created_at": "2026-11-23T10:00:00Z"
}
```

**Story and bug draft schema (version 1)**

```json
{
  "schema_version": "1.0",
  "draft_id": "D-0001",
  "kind": "story | bug",
  "title": "Apply a valid discount code at checkout",
  "given": ["a logged-in user is on the checkout page"],
  "when": ["they apply a valid discount code"],
  "then": ["the order total updates"],
  "actual": "the total does not change",
  "severity": "major",
  "source_refs": ["teams:thread/abc123", "automation:run/778#step4"],
  "evidence": ["screenshot:run778-step4.png", "log:run778.txt"],
  "spec_ref": "STORY-118",
  "labels": ["AI-generated"],
  "dedupe_key": "checkout|discount|total-unchanged",
  "approval": { "status": "pending | approved | edited | rejected", "approver": null, "at": null }
}
```

The field names are a starting point for the plan phase. The proposal fixes the idea (mandatory evidence, structured JSON) but not the exact names. The values shown are examples only, and "actual" and "severity" apply to bugs.

## 5. Approval tiers and action rules

Only comments and links run automatically. Creating a story or bug, and every other change, waits for the owner.

| Tier        | What it covers                                                                       | Approval                             | Examples                                                  |
|-------------|--------------------------------------------------------------------------------------|--------------------------------------|-----------------------------------------------------------|
| 0: Read     | Ingest, mask, analyse                                                                | None                                 | Reading a Teams channel that opted in, scoring a finding  |
| 1: Annotate | Labelled comments and evidence links on existing tickets                             | None, always labelled "AI-generated" | "Possible new scope, see SOW 4.2" on a ticket             |
| 2: Change   | Create stories and bugs, create change-request tickets, change dates, reassign work  | Owner approves, edits or rejects     | A bug with screenshot raised from a failed automation run |
| 3: Never    | Client communication, deleting or closing items, editing the SOW, per-person metrics | Not allowed                          | Emailing the client, closing a bug                        |

| ID     | Rule                                                                                                                                                                     | Source   | Enforced by |
|--------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| ACT-1  | Tier 2 actions run only after a recorded owner approval                                                                                                                  | Proposal | Code        |
| ACT-2  | Tier 1 comments MUST carry the "AI-generated" label and an evidence link                                                                                                 | Proposal | Code        |
| ACT-3  | Tier 3 actions are blocked at the executor. The agents may draft text for a person to send, nothing more                                                                 | Proposed | Code        |
| ACT-4  | The decision card offers three choices for scope drift (raise a change request, absorb with a stated trade-off, reject) and approve, edit or reject for stories and bugs | Proposal | Review      |
| ACT-5  | "Absorb" MUST record a written trade-off before it is accepted                                                                                                           | Proposal | Code        |
| ACT-6  | Writes are idempotent. The same approved draft run twice creates one ticket, matched by its dedupe key                                                                   | Proposed | Code        |
| ACT-7  | Before creating, the executor checks the backlog for an existing item with the same dedupe key                                                                           | Proposed | Code        |
| ACT-8  | An approval expires after 7 days. An expired draft is re-verified before it can be approved again                                                                        | Proposed | Code        |
| ACT-9  | Each project has a kill switch that stops Tier 1 and Tier 2 actions at once                                                                                              | Proposal | Code        |
| ACT-10 | In the MVP, Tier 2 writes go only to a sandbox Jira / ADO project                                                                                                        | Team     | Code        |
| ACT-11 | Every rejection is logged with the owner's reason and used to tune thresholds                                                                                            | Proposal | Eval        |

ACT-8 sets a 7-day expiry as a starting value. Confirm or change it in the open decisions (section 14).

## 6. Evidence and verification

A finding reaches the owner only if its evidence can be checked. The verifier blocks everything else.

| ID    | Rule                                                                                                                                             | Source   | Enforced by |
|-------|--------------------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| EVD-1 | Every finding cites its source (message, ticket or run) and the baseline item it was compared with (SOW clause or backlog item)                  | Proposal | Code        |
| EVD-2 | No citation, no flag. A finding without one is never shown                                                                                       | Proposal | Code        |
| EVD-3 | The verifier rejects a finding when the citation does not exist, confidence is below the threshold, or the impact calculation does not reproduce | Proposal | Code        |
| EVD-4 | The verifier is limited to citation and calculation checks. It does not rewrite or re-judge findings                                             | Proposal | Code        |
| EVD-5 | Every impact estimate lists its inputs: the velocity history and the comparable items used                                                       | Proposal | Eval        |
| EVD-6 | The starting confidence threshold is 0.70. It is tuned from owner accept and reject rates                                                        | Proposed | Eval        |
| EVD-7 | When no baseline item matches, the agent raises an open question to the owner. It MUST NOT invent a requirement                                  | Proposed | Eval        |
| EVD-8 | A bug draft MUST include steps, expected and actual result, at least one screenshot, and a log or run link                                       | Team     | Code        |
| EVD-9 | Rejected findings are kept in the log with the reason, and reviewed every week                                                                   | Proposal | Review      |

**What the owner sees on every card**

1.  The source message, ticket or run, as a link

2.  The baseline clause or item it conflicts with

3.  The estimated impact in days, and the inputs behind it

4.  The confidence, and the verifier verdict

5.  For bugs: screenshots and logs, shown in place

A card missing any of these items MUST NOT be sent (EVD-2).

## 7. Story and bug format

Every story and bug is written in Given / When / Then and carries its evidence, so that a developer and an automation test read the same thing.

| ID    | Rule                                                                                                                                  | Source   | Enforced by |
|-------|---------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| FMT-1 | Stories and bugs MUST use Given / When / Then. Each Then line states one observable result                                            | Team     | Code        |
| FMT-2 | One story covers one outcome. If a story needs more than one When, it is split                                                        | Proposed | Eval        |
| FMT-3 | A story links to its source (Teams thread, mail, SOW clause or tracker item). Personal names are masked                               | Team     | Code        |
| FMT-4 | A bug MUST include environment, steps, expected result, actual result, severity, screenshots and a log or run link                    | Team     | Code        |
| FMT-5 | Every draft carries the "AI-generated" label, and the label stays after approval                                                      | Proposal | Code        |
| FMT-6 | A bug links to the story (spec) it breaks. A bug with no matching spec is flagged as a possible missing story                         | Team     | Eval        |
| FMT-7 | Duplicates are checked by dedupe key and by similarity to open items. A match is shown to the owner instead of creating a second item | Proposed | Code        |
| FMT-8 | Screenshots and logs are masked for personal and client data before they are attached                                                 | Proposed | Code        |
| FMT-9 | Stories SHOULD pass a quick INVEST check (independent, negotiable, valuable, estimable, small, testable) before reaching the owner    | Proposed | Eval        |

**Story template**

```markdown
Title: <one outcome in plain words>
Given <starting state>
When <one action>
Then <one observable result>
(And <extra Given / Then lines as needed>)
Source: <thread / mail / SOW clause / ticket link>
Spec ref: <story id once created>
Labels: AI-generated
Open questions: <anything the agent could not ground>
```

**Bug template**

```markdown
Title: <what fails, where>
Environment: <build, browser or device, test data set>
Given <starting state>
When <the step that fails>
Then <expected result>
Actual: <what happened instead>
Severity: <critical | major | minor>
Evidence: <screenshot links>, <log link>, <automation run link and step>
Spec ref: <story it breaks>
Labels: AI-generated, automation-found
Dedupe key: <area | feature | failure signature>
```

The examples in the schema in section 4 follow these templates. Agree the final field list with the owner of the tracker in each account, since Jira and ADO name some fields differently.

## 8. Data, privacy and security

No personal or client data reaches a model unmasked, and the demo uses synthetic data only.

| ID     | Rule                                                                                                                                                           | Source   | Enforced by |
|--------|----------------------------------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| DAT-1  | The demo and the MVP use a synthetic project only: generated SOW, backlog, Teams threads, sprint history and automation results. No real Zensar or client data | Proposal | Review      |
| DAT-2  | Names, email addresses and client identifiers are masked (Microsoft Presidio) before any text reaches an LLM                                                   | Proposal | Code        |
| DAT-3  | Sentinel monitors opted-in project channels only. It excludes 1:1 chats and personal mailboxes                                                                 | Proposal | Code        |
| DAT-4  | Models run inside the Zensar Azure tenant, with no training on customer data                                                                                   | Proposal | Review      |
| DAT-5  | Access uses Entra ID delegated permissions, so the agent sees only what the owner can already see                                                              | Proposal | Code        |
| DAT-6  | Ingestion tokens are read-only. Write tokens are held only by the action executor and are scoped to one project                                                | Proposed | Code        |
| DAT-7  | Secrets and tokens live in a vault, never in prompts, logs, schemas or the repo                                                                                | Proposed | Code        |
| DAT-8  | Raw messages are not stored. The system keeps masked text and a link back to the source                                                                        | Proposed | Code        |
| DAT-9  | Screenshots and logs attached to bugs are masked first (see FMT-8)                                                                                             | Proposed | Code        |
| DAT-10 | A shadow run on a live project needs written client consent and the owner's agreement                                                                          | Proposed | Review      |
| DAT-11 | Retention period for masked text and audit logs is set before the plan phase ends                                                                              | Proposed | Review      |

DAT-8 and DAT-11 are suggestions. The proposal says data is masked and access is limited, but it does not say what is stored or for how long.

## 9. Fairness and responsible AI

Sentinel flags work, not people, and it explains every flag it raises.

| ID     | Rule                                                                                                                                                  | Source   | Enforced by |
|--------|-------------------------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| RAI-1  | Flags attach to work items and requests, never to individuals                                                                                         | Proposal | Code        |
| RAI-2  | There are no per-person productivity metrics, so the agent cannot become a surveillance tool                                                          | Proposal | Review      |
| RAI-3  | Detection is tested for precision and recall across writing styles (Indian English, non-native phrasing, terse and verbose messages) and across teams | Proposal | Eval        |
| RAI-4  | An alert fires if one team or writing style triggers disproportionately more flags                                                                    | Proposal | Eval        |
| RAI-5  | Every flag shows its source link, the baseline clause or item, and the inputs to the impact calculation                                               | Proposal | Code        |
| RAI-6  | Every AI-created item and comment is labelled "AI-generated"                                                                                          | Proposal | Code        |
| RAI-7  | Owner accept and reject rates are tracked weekly, and rejected flags are reviewed                                                                     | Proposal | Review      |
| RAI-8  | The owner can override or reject any output, and a rejection never counts against the owner or the author of the message                              | Proposed | Review      |
| RAI-9  | After a wrong write, Tier 2 is switched off for that project until the cause is found and logged                                                      | Proposed | Review      |
| RAI-10 | The agent MUST NOT draw conclusions about a person's behaviour, intent or performance from messages                                                   | Proposed | Eval        |

## 10. Spec-driven development and the work board

The team builds Sentinel spec first: the approved story is the contract, and the plan, tasks, code and tests all trace back to it. The same flow applies to the stories Sentinel creates for others.

1.  **Spec.** An approved story in Given / When / Then. Nothing is planned until the spec is approved.

2.  **Plan.** A short approach and design note written from the spec, with the open questions listed.

3.  **Tasks.** The plan is cut into small tasks on the work board. Each task has inputs, acceptance criteria and a credit quote.

4.  **Build.** Code and prompts are written against the spec, one task at a time.

5.  **Test.** Automation checks every Given / When / Then line. A failure becomes a bug linked to its spec.

| ID    | Rule                                                                                                                                | Source   | Enforced by |
|-------|-------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| SDD-1 | No plan without an approved spec, and no task without a plan                                                                        | Team     | Review      |
| SDD-2 | The plan note uses fixed headings: goal, approach, design, risks, open questions, test approach                                     | Proposed | Review      |
| SDD-3 | A task is small enough to finish in one working day and touches one agent or one connector                                          | Proposed | Review      |
| SDD-4 | Each task lists its inputs, acceptance criteria (copied from the spec's Given / When / Then lines) and its credit quote (see CST-1) | Team     | Review      |
| SDD-5 | Each agent sees only its own task and the files it needs, not the whole repo or the whole BRD                                       | Team     | Review      |
| SDD-6 | Branches are named sentinel/<story-id>-<short-name>, and every pull request links its spec                                      | Proposed | Code        |
| SDD-7 | Each Given / When / Then line has at least one automated test, named after the spec id                                              | Proposed | Eval        |
| SDD-8 | A change to a spec after approval goes back through approval, then the plan and tasks are updated                                   | Team     | Review      |
| SDD-9 | Prompts and schemas live in the repo and are versioned like code                                                                    | Proposed | Code        |

**Traceability chain.** Request, story (spec), plan, task, pull request, test, bug. Each link holds the id of the one before it.

**Work board columns**

| Column      | A card enters when                                      | A card leaves when                   |
|-------------|---------------------------------------------------------|--------------------------------------|
| Backlog     | A spec is approved                                      | A plan note exists                   |
| Ready       | The task has inputs, criteria and a quote within budget | Someone starts it                    |
| In progress | A branch is open                                        | A pull request is open               |
| In review   | The pull request links its spec                         | A reviewer approves                  |
| In test     | Automated tests for its Given / When / Then lines pass  | All of them pass, or a bug is raised |
| Done        | Definition of done is met (section 11)                  | Never                                |

## 11. Quality gates and evaluation

Work moves forward only when it passes the gate in front of it. The headline gate is 80% precision on a labelled synthetic test set before any pilot.

| Gate              | Criterion                                                                                    | Signs off                  | Source   |
|-------------------|----------------------------------------------------------------------------------------------|----------------------------|----------|
| G0: Rulebook      | All seven members have read it, open decisions in section 14 are closed                      | Lead                       | Proposed |
| G1: Spec ready    | Definition of ready is met for the story                                                     | Domain owner               | Team     |
| G2: Task done     | Definition of done is met for the task                                                       | Reviewer                   | Team     |
| G3: Agent quality | At least 80% precision on the labelled synthetic test set                                    | AI and data engineer, lead | Proposal |
| G4: Fairness      | Precision and recall hold across writing styles and teams, with no alert from RAI-4          | AI and data engineer       | Proposal |
| G5: Shadow run    | Owner accept and reject rates reviewed, no wrong write in the run                            | Domain owner               | Proposed |
| G6: Demo ready    | End-to-end run on the synthetic project, from signal to approved story or bug in the sandbox | Lead, co-lead              | Proposed |

| ID    | Rule                                                                                                                                                  | Source   | Enforced by |
|-------|-------------------------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| QLT-1 | The test set is labelled by the domain owner and a second person. Disagreements are settled before use                                                | Proposed | Review      |
| QLT-2 | The test set covers in-scope, clarification and new-scope requests, in a mix of writing styles                                                        | Proposal | Eval        |
| QLT-3 | The test set is never used to tune prompts. A separate tuning set is kept                                                                             | Proposed | Eval        |
| QLT-4 | Metrics recorded each run: precision, recall, owner accept rate, time from request to decision, share of stories and bugs approved with minimal edits | Proposal | Eval        |
| QLT-5 | Test set size and class balance are set in week 1 (see section 14)                                                                                    | Proposed | Review      |

**Definition of ready (a spec)**

- [ ] Given / When / Then lines are written, and each Then is observable

- [ ] Source link and baseline reference are attached

- [ ] The owner has approved it

- [ ] Open questions are listed, or none remain

**Definition of done (a task)**

- [ ] Code and prompts match the spec and the schemas in section 4

- [ ] Every Given / When / Then line has a passing automated test

- [ ] The pull request links its spec and has been reviewed

- [ ] Credits used are recorded against the quote

- [ ] The audit log records the actions the change performs

## 12. Cost and credit rules

Credits are decided before agents run: this rulebook, the work board and a quote per task are the three plan-phase controls. The caps below are starting rules, and the actual budget numbers are set in week 1.

| ID     | Rule                                                                                                                                  | Source   | Enforced by |
|--------|---------------------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| CST-1  | Every task gets a credit quote before it starts: expected model calls, tokens and credits                                             | Team     | Review      |
| CST-2  | Every task and every run has a budget cap. A run that passes the cap pauses for a human OK                                            | Team     | Code        |
| CST-3  | This rulebook, the schemas and the templates are loaded as a cached prefix, not re-sent in full on every call                         | Team     | Code        |
| CST-4  | Cheap deterministic checks run before any LLM call: schema validation, duplicate match, rule-based filters                            | Proposed | Code        |
| CST-5  | A small model handles parsing, formatting and chit-chat filtering. A stronger model handles decomposition, scope reasoning and review | Proposed | Code        |
| CST-6  | Retrieval returns only the relevant chunks. The whole BRD, SOW or backlog is never pasted into a prompt                               | Proposed | Code        |
| CST-7  | Revision loops are capped at 2 rounds. After that the draft goes to the owner with its open questions                                 | Proposed | Code        |
| CST-8  | Sentinel is event-driven: it reacts to new messages, tickets and runs instead of polling                                              | Proposed | Code        |
| CST-9  | Classifications and baseline lookups are cached and reused until the source changes                                                   | Proposed | Code        |
| CST-10 | Credits used per approved story and per approved bug are recorded as a metric                                                         | Proposed | Eval        |

**Quote template (one per task)**

```markdown
Task: <id and name>
Spec ref: <story id>
Model calls expected: <number, by model tier>
Tokens expected: <input / output>
Credits quoted: <number>
Budget cap: <number>
Actual credits: <filled in when done>
```

The rulebook idea (a standing instruction file), the work board and the quoting step are the team's own plan-phase proposals. The remaining rules, such as model routing and the 2-round loop cap, are suggestions to confirm.

## 13. Audit, logging and change control

Every decision can be reconstructed from the log, and the rulebook itself changes only through a recorded process.

| ID    | Rule                                                                                                                   | Source   | Enforced by |
|-------|------------------------------------------------------------------------------------------------------------------------|----------|-------------|
| AUD-1 | The audit log is immutable. Entries are appended, never edited or deleted                                              | Proposal | Code        |
| AUD-2 | Each entry records the input evidence, the model output, the verifier verdict, the human decision and the action taken | Proposal | Code        |
| AUD-3 | Each entry carries the schema version, the prompt version and the model name                                           | Proposed | Code        |
| AUD-4 | Rejected and dropped findings are logged as well as accepted ones                                                      | Proposal | Code        |
| AUD-5 | The log can answer "why was this created?" for any story or bug, back to the source message or run                     | Proposed | Eval        |
| AUD-6 | The rulebook has a version number. Every change is recorded with date, author, reason and approver                     | Proposed | Review      |
| AUD-7 | A rule exception needs a written reason, an approver and an end date. It is listed in the rulebook while it lasts      | Proposed | Review      |
| AUD-8 | The rulebook is reviewed at each quality gate, and changed only when a gate shows a rule is wrong or missing           | Proposed | Review      |

**Audit log entry**

| Field                                        | Content                                                |
|----------------------------------------------|--------------------------------------------------------|
| entry_id, timestamp                          | Unique id and time                                     |
| project_id                                   | Which project                                          |
| input_refs                                   | Source links and masked text hashes                    |
| agent, model, prompt_version, schema_version | What produced the output                               |
| output_ref                                   | The finding or draft produced                          |
| verifier_verdict                             | Pass or reject, with reason                            |
| decision                                     | Approved, edited, rejected, or absorbed with trade-off |
| approver                                     | The owner who decided                                  |
| action                                       | The tracker write or comment made, with the ticket id  |
| credits                                      | Credits used for the run                               |

**Rulebook change log**

| Version | Date       | Change                      | Approved by |
|---------|------------|-----------------------------|-------------|
| 0.1     | 2026-11-23 | First draft for team review | Pending     |

## 14. Open decisions and pre-plan checklist

Ten decisions must be closed before the plan phase starts, because each one changes scope, cost or the schemas.

| \#  | Decision                                          | Options                                                                    | Suggested owner            |
|-----|---------------------------------------------------|----------------------------------------------------------------------------|----------------------------|
| 1   | Teams and Graph in the demo                       | Real Graph connection, or a simulated chat feed                            | Lead, M365 developer       |
| 2   | Orchestration framework                           | LangGraph, or Microsoft Agent Framework                                    | Lead, AI engineer          |
| 3   | First sandbox tracker                             | ADO (Marsh) or Jira (Assurant), or both                                    | Lead, integration engineer |
| 4   | Automation tool and result format                 | Which test tool, and how it exports results and screenshots                | Integration engineer       |
| 5   | Who plays the owner in the demo                   | A team member, or a PM volunteer                                           | Lead                       |
| 6   | Retention for masked text and audit logs (DAT-11) | Length of time, and where stored                                           | Lead, domain owner         |
| 7   | Starting thresholds                               | Confidence 0.70 (EVD-6), approval expiry 7 days (ACT-8), confirm or change | AI engineer, domain owner  |
| 8   | Test set size and balance (QLT-5)                 | Number of labelled items per class and writing style                       | AI engineer, domain owner  |
| 9   | Credit budget and model tiers (CST-2, CST-5)      | Cap per task and per run, model per step                                   | Lead, AI engineer          |
| 10  | Week-by-week dates                                | Dates for the four-week plan and the poster session                        | Lead, co-lead              |

**Checklist before the plan phase**

- [ ] All seven members have read this rulebook and raised their comments

- [ ] The ten open decisions above are closed and the rules updated

- [ ] Schemas in section 4 are committed to the repo with version 1.0

- [ ] Story, bug and quote templates are agreed with the domain owner

- [ ] The synthetic project is specified: SOW, backlog, chat threads, sprint history, automation results

- [ ] Sandbox access to the first tracker is confirmed

- [ ] Roles in section 3 have names and backups

- [ ] The work board exists with the columns in section 10

- [ ] Rulebook version 1.0 is signed off by the lead and the co-lead (gate G0)

Once gate G0 is signed, week 1 of the plan phase starts with the work board and the first quotes.
