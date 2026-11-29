# SPEC-03: Classify a request against the SOW

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E3 Analysis agents
**Rules:** AGT-1, AGT-2, EVD-1, CST-6 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A masked request asking for single sign-on, and a synthetic SOW that does not include it
**When** The scope-drift agent runs
**Then** The finding is new_scope, cites the SOW clause it compared with, and carries a confidence between 0 and 1
**And** The finding validates against schemas/finding.v1.json

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec03_sso_request_is_new_scope`
- `test_spec03_finding_cites_a_real_clause`
- `test_spec03_output_validates_against_schema`
- `test_spec03_prompt_contains_only_retrieved_clauses` (no full SOW in the prompt)

## Implementation notes

- Retrieve the top few clauses with BM25 and put only those in the prompt (CST-6).
- Ask the model for JSON only. Validate it. On invalid output retry once, then reject the finding (AGT-1, CST-7).
- In-scope and clarification requests must also work. The labelled test set covers all three classes.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-03 and the rule IDs above
