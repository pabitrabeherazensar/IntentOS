# SPEC-02: Block an unverifiable finding

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E5 Verifier and orchestrator
**Rules:** EVD-2, EVD-3, EVD-4, EVD-6, AUD-4 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A finding that cites a clause that does not exist in the loaded baseline
**When** The verifier runs
**Then** The finding is rejected, logged with a reason, and never shown to the owner

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec02_missing_clause_is_rejected`
- `test_spec02_rejection_is_logged_with_reason`
- `test_spec02_rejected_finding_never_reaches_the_card_list`
- `test_spec02_confidence_below_threshold_is_rejected` (threshold 0.70)

## Implementation notes

- The verifier is plain code: check each `baseline_refs` id exists in the baseline index, check confidence against the threshold in config, and recompute impact where present.
- Do not use an LLM to judge the finding (EVD-4). Citation and calculation checks only.
- A finding with no `baseline_refs` is allowed only if it carries an `open_question` (EVD-7).

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-02 and the rule IDs above
