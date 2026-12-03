# SPEC-14: Teams channels and a shared mailbox as read-only sources

**Status:** Approved (owner approved the plan that contains this spec, 2026-12-03)
**Priority:** Added after the one-day scope (not P0)
**Epic:** E1 Ingest / E4 Story and bug agent
**Rules:** DAT-2, DAT-3, DAT-5, DAT-6, DAT-7, DAT-8, DAT-10, EVD-7, RAI-1, CST-2, AUD-1, AUD-2, PRN-1 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A project config that opts in named Teams channels and one shared project mailbox
**When** The user runs a sync
**Then** Messages are read with read-only Graph calls, grouped into threads, masked before any model, and turned into story drafts
**And** Only masked drafts and open questions come back to Claude Code, never raw text

**Given** A config that names a wildcard, a 1:1 chat, a missing ID, or the signed-in user's own mailbox
**When** Sources are built
**Then** They are refused with a plain message (DAT-3)

**Given** Sources are not enabled in the config
**When** A sync is requested
**Then** Nothing is read

**Given** A thread that was already processed and has no new messages
**When** The next sync runs
**Then** It is skipped; at most `max_threads` threads are processed per sync

**Given** The run budget is reached during a sync
**When** The next thread needs a model call
**Then** The sync stops, reports it, and does not mark unprocessed threads as seen

**Given** The user has not signed in
**When** A sync is requested
**Then** The answer says to run `sentinel-graph-login`; the server never prompts for credentials

**Given** A signed-in user
**When** They run `sentinel-graph-check`
**Then** It lists the teams and channels (names and IDs only) and reports each configured source as OK or with the exact failure

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec14_teams_messages_become_threads_with_replies_and_links`
- `test_spec14_system_and_deleted_messages_are_skipped_and_html_stripped`
- `test_spec14_mail_groups_by_conversation_and_trims_quoted_replies`
- `test_spec14_only_get_requests_are_ever_made`
- `test_spec14_paging_and_throttle_retry`
- `test_spec14_config_rejects_wildcards_chats_and_missing_ids`
- `test_spec14_personal_mailbox_is_refused`
- `test_spec14_sources_are_off_by_default`
- `test_spec14_sync_masks_before_model_and_returns_no_raw_text`
- `test_spec14_sync_skips_seen_threads_and_respects_max_threads`
- `test_spec14_sync_stops_when_budget_pauses`
- `test_spec14_sync_state_and_audit_hold_no_text`
- `test_spec14_missing_login_gives_plain_message_not_a_prompt`
- `test_spec14_check_lists_teams_channels_and_reports_each_source`
- `test_spec14_no_secret_in_scaffold`

## Implementation notes

- Delegated sign-in (device code), no client secret, no application permissions (DAT-5). Scopes: `User.Read`, `Team.ReadBasic.All`, `Channel.ReadBasic.All`, `ChannelMessage.Read.All`, `Mail.Read.Shared` (MSAL adds `offline_access` itself).
- The Graph client has only a GET method (DAT-6). Author names are never read into the thread text or stored (RAI-1, DAT-8).
- Sync state holds thread ids and last-message ids only. The token cache is a git-ignored local file; proposed EXC-9 records that DAT-7 says vault.
- Built and tested offline against a fake Graph. Response shapes follow the Graph documentation and are not yet verified against a real tenant.
- Out of scope: attachments, 1:1 chats, push notifications, live automation hookup.

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-14 and the rule IDs above
