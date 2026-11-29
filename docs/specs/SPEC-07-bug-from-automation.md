# SPEC-07: Bug from an automation run

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E4 Story and bug agent
**Rules:** FMT-1, FMT-4, FMT-6, FMT-8, EVD-8 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A failed automation run, in the run-result format (schemas/run-result.v1.json), with a screenshot and a log
**When** The story and bug agent runs
**Then** A bug draft in Given / When / Then is produced, with steps, expected and actual result, severity, screenshot, log link and spec reference
**And** The draft validates against schemas/draft.v1.json and waits for approval

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec07_failed_run_becomes_bug_draft`
- `test_spec07_bug_has_screenshot_and_log_evidence`
- `test_spec07_bug_given_when_then_come_from_the_steps`
- `test_spec07_missing_spec_ref_is_flagged_as_possible_missing_story`
- `test_spec07_passed_run_creates_no_bug`

## Implementation notes

- Map the run to Given / When / Then in code: Given = steps before `failed_step`, When = the failed step, Then = `expected`. The model may tidy the wording and set severity. Evidence fields come from the run, never from the model.
- Use Playwright against a small synthetic demo page to produce a few real failed runs with screenshots. Save them in `data/synthetic/runs/`.
- Mask the log text before it is attached (FMT-8). Screenshots are of a synthetic page, so no personal data.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-07 and the rule IDs above
