# SPEC-10: Budget cap pause

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E9 Guardrail modules and platform
**Rules:** CST-1, CST-2, CST-7, CST-10 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A run that has reached its credit cap
**When** The next model call is requested
**Then** The run pauses and asks a person before it continues
**And** The pause is logged

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec10_run_pauses_at_cap`
- `test_spec10_continue_requires_explicit_human_ok`
- `test_spec10_calls_and_tokens_are_counted_per_run`
- `test_spec10_revision_loop_stops_after_two_rounds`

## Implementation notes

- Count calls and tokens in the one LLM wrapper. The free GitHub Models tier is rate limited, so also handle rate-limit errors by pausing, not crashing.
- Keep the cap in config. Record calls per approved story and per approved bug as the cost metric (CST-10).

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-10 and the rule IDs above
