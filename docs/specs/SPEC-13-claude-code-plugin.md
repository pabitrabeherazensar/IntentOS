# SPEC-13: Sentinel as a Claude Code plugin

**Status:** Approved (owner approved the plan that contains this spec, 2026-12-02)
**Priority:** Added after the one-day scope (not P0)
**Epic:** E4 Story and bug agent / E6 Decision card
**Rules:** PRN-1, ACT-1, AGT-6, ACT-9, DAT-2, DAT-7, DAT-8, EVD-7, FMT-1 to FMT-5, AUD-1, AUD-2, RAI-1 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A project installs the plugin and has a `.sentinel/` folder with its own config and baseline
**When** A user asks for a story from a discussion file
**Then** The server reads the file and masks it before any model
**And** Only masked text and the draft come back to Claude Code
**And** Nothing is written to the tracker

**Given** A failed run-result file with a screenshot and a log
**When** The user asks for a bug
**Then** A bug draft is returned; a passed run gives no bug, and a vague or invalid input asks a question instead of inventing a requirement

**Given** A reviewed draft
**When** The user sends it for approval
**Then** It is queued as pending with the requester and the tracker is untouched

**Given** A pending item
**When** Approve is called
**Then** The approver is the operating-system user known to the server, never a name supplied by the model
**And** The shipped plugin never allow-lists approve, so a person is asked every time
**And** Approve is blocked when the kill switch is on

**Given** A prompt that contains an email or a deny-listed name
**When** It is submitted in Claude Code
**Then** The prompt hook blocks it and tells the user to pass a file path instead

**Given** `SENTINEL_HOME` is not set
**When** The core runs
**Then** It behaves exactly as before, using the repo layout

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec13_plugin_manifests_are_valid`
- `test_spec13_draft_story_masks_file_before_model`
- `test_spec13_draft_bug_from_run_file`
- `test_spec13_passed_run_gives_no_bug`
- `test_spec13_vague_input_asks_not_invents`
- `test_spec13_submit_queues_pending_without_tracker_write`
- `test_spec13_approve_uses_os_user_not_model_name`
- `test_spec13_approve_blocked_when_kill_switch_on`
- `test_spec13_shipped_config_does_not_allowlist_approve`
- `test_spec13_prompt_hook_blocks_email_and_deny_list_names`
- `test_spec13_sentinel_home_override_and_default_unchanged`

## Implementation notes

- Logic lives in `src/sentinel/plugin_service.py` (plain Python, no MCP SDK); `src/sentinel/mcp_server.py` is a thin stdio wrapper; `src/sentinel/hook.py` holds the hook checks.
- The tracker write token lives only in the MCP server process (AGT-6). `executor.py` stays the only writer.
- Residual risk: text typed into Claude Code reaches Claude's model before Sentinel can mask it. Mitigated by the prompt hook and file-path inputs; recorded as EXC-8 in `docs/one-day-build.md` for the lead to confirm.
- Approve through Claude Code relies on the permission prompt and the hook; the Streamlit card that was a stronger path was removed on 2026-12-02. Never add `approve` to an allow list.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-13 and the rule IDs above
