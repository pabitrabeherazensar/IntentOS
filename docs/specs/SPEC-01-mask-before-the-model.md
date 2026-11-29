# SPEC-01: Mask before the model

**Status:** Approved
**Priority in the one-day build:** P0
**Epic:** E1 Ingestion and masking
**Rules:** DAT-2, DAT-8, PRN-3 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A Teams-style message that contains a person's name and an email address
**When** The message is ingested
**Then** The stored text and every model input hold masked tokens, and no raw name or email

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec01_masks_name_and_email_in_stored_text`
- `test_spec01_model_input_contains_no_raw_pii` (use the fake LLM client and assert on the recorded prompt)
- `test_spec01_stores_masked_text_and_source_ref_only`

## Implementation notes

- Wrap the LLM client so every call passes through one `mask()` function. No code path may call a model with unmasked text.
- Use Presidio with the small spaCy English model to keep install time down.
- Store the masked text and a link back to the source, never the raw message (DAT-8).

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-01 and the rule IDs above
