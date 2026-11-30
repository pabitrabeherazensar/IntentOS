# SPEC-12: Chat assistant for PM, PO and BA

**Status:** Approved (owner approved the plan that contains this spec, 2026-11-30)
**Priority:** Added after the one-day scope (not P0)
**Epic:** E4 Story and bug agent / E6 Decision card
**Rules:** PRN-1, ACT-1, AGT-6, DAT-2, DAT-8, EVD-7, FMT-1 to FMT-5, CST-2, AUD-1, AUD-2, RAI-1 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A PM pastes a discussion that contains a name and an email
**When** They ask for a story
**Then** The text is masked before any model, storage or audit entry
**And** A story draft in Given / When / Then with the AI-generated label and a source is shown
**And** Nothing is written to the tracker

**Given** A request too vague to ground (no clause matches, or the model cannot quote the text)
**When** The assistant runs
**Then** It asks a question or lists open questions and does not invent a requirement

**Given** A failed run-result file
**When** They ask for a bug
**Then** A bug draft is shown with steps, expected, actual, severity, screenshot and masked log
**And** A passed run gives no bug and says why, and an invalid file is rejected with a plain message

**Given** A reviewed draft
**When** They choose "Send for approval"
**Then** It is queued as pending with who asked, the tracker is untouched, and the request is logged

**Given** The run has reached its budget cap
**When** The next model call is needed
**Then** The page says so and continues only after a person confirms

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec12_pasted_text_is_masked_and_becomes_story_draft`
- `test_spec12_vague_request_asks_instead_of_inventing`
- `test_spec12_failed_run_becomes_bug_draft`
- `test_spec12_passed_run_gives_no_bug`
- `test_spec12_invalid_run_file_is_rejected_plainly`
- `test_spec12_send_queues_pending_without_tracker_write`
- `test_spec12_edit_before_send_is_logged`
- `test_spec12_budget_cap_pauses_and_needs_human_ok`
- `test_spec12_page_renders`

## Implementation notes

- Logic lives in `src/sentinel/assistant.py`; `app/assistant.py` is a thin Streamlit page. The assistant holds no tracker (AGT-6). Only the owner card approves.
- "Requested by" is a typed name used for attribution only. It is never used for scoring (RAI-1).
- Until a real model is reachable the page runs on the scripted demo model and says so.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-12 and the rule IDs above
