# SPEC-06: No approval, no write

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E7 Action executor and audit
**Rules:** ACT-1, AGT-6, AUD-2 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A draft with no recorded approval
**When** The executor is asked to create it
**Then** Nothing is written to the tracker
**And** The attempt is logged as blocked

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec06_unapproved_draft_is_not_written`
- `test_spec06_pending_and_rejected_are_both_blocked`
- `test_spec06_blocked_attempt_is_logged`

## Implementation notes

- The executor is the only module that holds the tracker write token (AGT-6, DAT-6).
- Check `approval.status` is approved or edited, and that `approver` and `at` are set, before any write.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-06 and the rule IDs above
