# SPEC-04: Impact in days, with its inputs

**Status:** Approved
**Priority in the one-day build:** P2 (defer in the one-day build)
**Epic:** E3 Analysis agents / E5 Verifier
**Rules:** EVD-3, EVD-5 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A new_scope finding and the synthetic sprint history
**When** The schedule-risk agent runs
**Then** The impact in days is returned with the comparable items used
**And** The verifier can recompute the same number from those inputs

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec04_impact_lists_its_inputs`
- `test_spec04_verifier_recomputes_the_same_value`
- `test_spec04_mismatched_calculation_is_rejected`

## Implementation notes

- Deferred in the one-day build. If skipped, the card shows 'impact: not estimated in this demo' and the card rule EVD-5 is logged as an exception.
- When built: let the model only choose comparable item ids. Compute the days with a deterministic function (for example the median cycle time of those items), so the verifier recomputes it in code.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-04 and the rule IDs above
