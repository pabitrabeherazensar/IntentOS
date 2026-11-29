# SPEC-09: Kill switch

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E7 Action executor and audit
**Rules:** ACT-9, RAI-9 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A project whose kill switch is on in its config file
**When** Any Tier 1 or Tier 2 action is requested
**Then** The action is blocked
**And** The block is logged

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec09_kill_switch_blocks_tier2_write`
- `test_spec09_kill_switch_blocks_tier1_comment`
- `test_spec09_block_is_logged`
- `test_spec09_switch_off_allows_actions_again`

## Implementation notes

- One YAML file per project under `config/projects/`, with `kill_switch: true|false`. Read it on every action, not once at startup.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-09 and the rule IDs above
