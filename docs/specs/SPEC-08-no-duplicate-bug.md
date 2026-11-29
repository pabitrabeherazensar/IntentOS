# SPEC-08: No duplicate bug

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E7 Action executor and audit
**Rules:** ACT-6, ACT-7, FMT-7 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** An open issue in the sandbox that already has the same dedupe key
**When** A new draft with that key is approved
**Then** No second issue is created
**And** The owner is shown the existing item
**And** The decision is logged

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec08_existing_dedupe_key_blocks_creation`
- `test_spec08_owner_sees_link_to_existing_item`
- `test_spec08_different_key_still_creates`

## Implementation notes

- Before creating, search the sandbox issues for the hidden dedupe marker (see SPEC-05).
- Similarity matching beyond the exact key is optional (FMT-7 says SHOULD). Exact key first.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-08 and the rule IDs above
