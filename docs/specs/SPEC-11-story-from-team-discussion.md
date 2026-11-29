# SPEC-11: Story from a team discussion

**Status:** Draft - needs your OK before building
**Priority in the one-day build:** P0
**Epic:** E4 Story and bug agent
**Rules:** FMT-1, FMT-2, FMT-3, FMT-5, EVD-7, PRN-2 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A masked chat thread where the team agrees to support saved cards at checkout
**And** A baseline that lists this as new scope
**When** The story and bug agent runs on the thread
**Then** A story draft in Given / When / Then is produced, with a source link and the AI-generated label
**And** Anything it cannot ground in the thread or the baseline appears under open questions, not as an invented requirement
**And** The draft validates against schemas/draft.v1.json and waits for approval

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec11_thread_becomes_story_draft`
- `test_spec11_story_has_source_link_and_label`
- `test_spec11_ungrounded_detail_goes_to_open_questions`
- `test_spec11_story_covers_one_outcome`

## Implementation notes

- This spec was added during the handoff. The first ten specs covered bugs but not stories drafted from discussion, which is one of the three team requirements. Approve or change it before building.
- One story, one outcome (FMT-2). If the thread holds several outcomes, produce several drafts.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-11 and the rule IDs above
