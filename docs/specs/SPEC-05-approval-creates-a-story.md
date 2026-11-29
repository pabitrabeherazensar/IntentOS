# SPEC-05: Approval creates a story

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E6 Decision card / E7 Executor
**Rules:** ACT-1, ACT-6, FMT-3, FMT-5, ROL-1 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** An approved story draft
**When** The owner chooses approve on the card
**Then** Exactly one story is created in the sandbox tracker
**And** It carries the AI-generated label and a link to its source

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec05_approve_creates_one_issue`
- `test_spec05_issue_has_ai_generated_label_and_source_link`
- `test_spec05_approving_twice_creates_one_issue` (idempotent, ACT-6)
- `test_spec05_approval_is_recorded_in_the_audit_log`

## Implementation notes

- Tracker for the one-day build: issues in a separate sandbox GitHub repo (see docs/one-day-build.md, exception EXC-3).
- Render the body from the story template in the rulebook (section 7): Given / When / Then, Source, Spec ref, Open questions.
- Embed the dedupe key in the body as a hidden marker, for example `<!-- dedupe:KEY -->`, so SPEC-08 can find it.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-05 and the rule IDs above
