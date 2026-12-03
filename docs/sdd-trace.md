# SDD trace: spec to tests, code and commit

How each spec was built under the SDD rules (rulebook section on SDD, SDD-1 to SDD-9). Written for the lead's review. Test names are the real ones in `tests/`. A test run is `py -m pytest -q` (101 passing at the time of writing).

## Process followed

| Rule | What happened |
| --- | --- |
| SDD-1 approved spec first | SPEC-01 to 10 were Approved. SPEC-11 was Draft and was built only after the owner said "Yes, approved". No spec file was edited. |
| SDD-2 plan with fixed headings | Two plans (hour 1 scaffold; whole project) used: goal, approach, design, risks, open questions, test approach. Each was approved before code. |
| SDD-3, SDD-5 small tasks, small context | One spec per branch. Only the spec and its rule IDs were read, never the whole rulebook. |
| SDD-7 tests named after the spec | Every Given / When / Then line has a `test_specNN_...` test, written and seen failing before the code. |
| SDD-9 schemas in the repo | `schemas/` holds the three given schemas plus four model-output schemas. CI validates all of them. |

## Trace

| Spec | Rules | Tests (file `tests/test_specNN_*.py`) | Main code | Commit |
| --- | --- | --- | --- | --- |
| SPEC-01 Mask before the model | DAT-2, DAT-8, PRN-3 | masks_name_and_email_in_stored_text; model_input_contains_no_raw_pii; stores_masked_text_and_source_ref_only | `guardrails/masking.py`, `llm/masked.py`, `sources/simulated.py` | ac25818 |
| SPEC-02 Block an unverifiable finding | EVD-2, EVD-3, EVD-4, EVD-6, AUD-4 | missing_clause_is_rejected; rejection_is_logged_with_reason; rejected_finding_never_reaches_the_card_list; confidence_below_threshold_is_rejected; plus no_refs_needs_open_question, verifier_does_not_use_a_model | `agents/verifier.py` | 74e1687 |
| SPEC-03 Classify against the SOW | AGT-1, AGT-2, EVD-1, CST-6 | sso_request_is_new_scope; finding_cites_a_real_clause; output_validates_against_schema; prompt_contains_only_retrieved_clauses; plus retry-once, unknown-fields and budget-wrapper tests | `agents/scope_drift.py`, `context/retrieval.py`, `guardrails/schema_check.py` | 8b05198 |
| SPEC-04 Impact with inputs | EVD-3, EVD-5 | impact_lists_its_inputs; verifier_recomputes_the_same_value; mismatched_calculation_is_rejected; plus unknown ids and new-scope-only | `agents/schedule_risk.py` | 4769d8a |
| SPEC-05 Approval creates a story | ACT-1, ACT-6, FMT-3, FMT-5, ROL-1 | approve_creates_one_issue; issue_has_ai_generated_label_and_source_link; approving_twice_creates_one_issue; approval_is_recorded_in_the_audit_log; plus bug body, reject | `executor.py`, `trackers/render.py` | 54206db |
| SPEC-06 No approval, no write | ACT-1, AGT-6, AUD-2 | unapproved_draft_is_not_written; pending_and_rejected_are_both_blocked; blocked_attempt_is_logged; plus only_executor_calls_create_issue | `executor.py`, `guardrails/audit.py` | db83106 |
| SPEC-07 Bug from automation | FMT-1, FMT-4, FMT-6, FMT-8, EVD-8 | failed_run_becomes_bug_draft; bug_has_screenshot_and_log_evidence; bug_given_when_then_come_from_the_steps; missing_spec_ref_is_flagged_as_possible_missing_story; passed_run_creates_no_bug; plus model cannot change evidence | `agents/story_bug.py` (`bug_from_run`) | 7ce84eb |
| SPEC-08 No duplicate bug | ACT-6, ACT-7, FMT-7 | existing_dedupe_key_blocks_creation; owner_sees_link_to_existing_item; different_key_still_creates; plus duplicate_decision_is_logged | `executor.py`, `trackers/fake.py` | 7eea85f |
| SPEC-09 Kill switch | ACT-9, RAI-9 | kill_switch_blocks_tier2_write; kill_switch_blocks_tier1_comment; block_is_logged; switch_off_allows_actions_again | `guardrails/killswitch.py`, `config.py` | db83106 |
| SPEC-10 Budget cap pause | CST-1, CST-2, CST-7, CST-10 | run_pauses_at_cap; continue_requires_explicit_human_ok; calls_and_tokens_are_counted_per_run; revision_loop_stops_after_two_rounds; plus token cap, rate limit, per-approved metric | `guardrails/budget.py` | db83106 |
| SPEC-11 Story from discussion | FMT-1, FMT-2, FMT-3, FMT-5, EVD-7, PRN-2 | thread_becomes_story_draft; story_has_source_link_and_label; ungrounded_detail_goes_to_open_questions; story_covers_one_outcome; plus nothing-grounded, draft logged | `agents/story_bug.py` (`story_from_thread`) | dd0f39b |
| SPEC-12 Chat assistant (added later, owner-approved) | PRN-1, ACT-1, AGT-6, DAT-2, DAT-8, EVD-7, FMT-1 to FMT-5, CST-2, AUD-1, AUD-2, RAI-1 | pasted_text_is_masked_and_becomes_story_draft; vague_request_asks_instead_of_inventing; failed_run_becomes_bug_draft; passed_run_gives_no_bug; invalid_run_file_is_rejected_plainly; send_queues_pending_without_tracker_write; edit_before_send_is_logged; budget_cap_pauses_and_needs_human_ok; page_renders; page_story_flow_end_to_end | `assistant.py`, `app/assistant.py`, `app/home.py` | see git log |
| SPEC-13 Claude Code plugin (added later, owner-approved) | PRN-1, ACT-1, AGT-6, ACT-9, DAT-2, DAT-7, DAT-8, EVD-7, FMT-1 to FMT-5, AUD-1, AUD-2, RAI-1 | plugin_manifests_are_valid; draft_story_masks_file_before_model; draft_bug_from_run_file; passed_run_gives_no_bug; vague_input_asks_not_invents; submit_queues_pending_without_tracker_write; approve_uses_os_user_not_model_name; approve_blocked_when_kill_switch_on; shipped_config_does_not_allowlist_approve; prompt_hook_blocks_email_and_deny_list_names; sentinel_home_override_and_default_unchanged; plus init scaffold, hook stays light, empty baseline | `plugin_service.py`, `mcp_server.py`, `hook.py`, `scaffold.py`, `plugin/`, `.claude-plugin/marketplace.json` | see git log |

Branches: `sentinel/spec-NN-...` per spec, stacked. SPEC-06, 09 and 10 share `sentinel/spec-06-09-10-scaffold` (one commit). The stack tip is `sentinel/demo-eval`.

## Work with no spec (named in `docs/one-day-build.md` as "none")

Synthetic data (`1106aad`), orchestrator, LangGraph wiring, GitHub adapters (`a29b2f7`), owner card (`23cd380`), evaluation harness, demo and README (`a9ebf87`), live-run fixes (`d7b9913`, `5232381`). Their tests are not named after a spec id: `test_orchestrator.py`, `test_owner_card.py`, `test_adapters.py`, `test_eval.py`, `test_demo.py`, `test_synthetic_data.py`, `test_schemas.py`.

## Departures from SDD, and gaps

- **SDD-6 branch names and PRs:** branches are `sentinel/spec-NN-name`, not `sentinel/<story-id>-<short-name>`, and no pull request exists, so no PR links a spec yet.
- **Fresh session per spec:** all specs were built in one session. Logged as EXC-6, lead to confirm.
- **SDD-4 task note and credit quote (CST-1):** no separate per-task note or credit quote was written. Acceptance criteria are the spec's own Given / When / Then lines.
- **CST-10 metric:** wired in a follow-up commit: the pipeline records model calls per queued item, and approval writes a `cost_recorded` audit entry per approved story or bug (`tests/test_spec10_cost_metric.py`). Calls are shared across drafts from one thread. Tokens and credits are not priced, only calls.
- **SPEC-03 and SPEC-01 on a real model:** their tests use a fake LLM. Model quality is unmeasured until `py -m sentinel.eval --live` runs. GitHub Models was blocked by the network when tried.
- **Live proof:** the sandbox tracker path (story, bug, duplicate block, kill switch, audit trail) ran against a real sandbox repo with the scripted model. The duplicate check needed a fix after the first live run (issue list lag), see `5232381`.
- **Exceptions awaiting the lead:** EXC-1 to EXC-4, EXC-6 and EXC-7 in `docs/one-day-build.md`.
| SPEC-14 Teams and Outlook sources (added later, owner-approved) | DAT-2, DAT-3, DAT-5, DAT-6, DAT-7, DAT-8, DAT-10, EVD-7, RAI-1, CST-2, AUD-1, AUD-2, PRN-1 | teams_messages_become_threads_with_replies_and_links; system_and_deleted_messages_are_skipped_and_html_stripped; mail_groups_by_conversation_and_trims_quoted_replies; only_get_requests_are_ever_made; paging_and_throttle_retry; config_rejects_wildcards_chats_and_missing_ids; personal_mailbox_is_refused; sources_are_off_by_default; sync_masks_before_model_and_returns_no_raw_text; sync_skips_seen_threads_and_respects_max_threads; sync_stops_when_budget_pauses; sync_state_and_audit_hold_no_text; missing_login_gives_plain_message_not_a_prompt; check_lists_teams_channels_and_reports_each_source; no_secret_in_scaffold; status_before_setup_is_plain_not_a_crash | `sources/graph_auth.py`, `graph_client.py`, `teams.py`, `outlook.py`, `config.py`, `sync.py`, `graph_cli.py` | see git log |
| SPEC-15 CI/CD failures to bugs with evidence (added later, owner-approved) | DAT-2, DAT-6, DAT-7, DAT-8, DAT-9, EVD-2, EVD-8, FMT-4, FMT-8, ACT-1, ACT-6, ACT-9, AGT-6, CST-2, AUD-1, AUD-2, RAI-1 | junit_failure_becomes_run_result_that_validates; junit_skips_passed_and_skipped_and_parses_expected_actual; junit_rejects_doctype_and_oversized_files; steps_come_from_output_or_fall_back_to_test_name; screenshot_matched_by_attachment_marker_or_name; failure_without_screenshot_or_log_is_reported_not_drafted; github_actions_reads_failed_runs_artifacts_and_logs; azure_devops_reads_failed_builds_and_artifacts; jenkins_reads_failed_builds_and_artifacts; folder_provider_reads_junit_and_screenshots; zip_reading_is_in_memory_capped_and_filtered; ci_calls_are_get_only; config_rejects_wildcards_and_missing_ids_and_is_off_by_default; bug_text_fields_are_masked_before_draft; sync_ci_drafts_masked_bugs_and_skips_seen_runs; sync_ci_stops_at_budget; same_failing_test_across_runs_gives_one_dedupe_key; approved_bug_attaches_masked_log_and_links_in_comment; screenshots_are_not_uploaded_unless_enabled; evidence_failure_keeps_the_issue_and_is_audited; duplicate_create_uploads_no_evidence; only_executor_uploads_evidence; evidence_paths_outside_evidence_dir_are_refused; github_tracker_stores_evidence_on_an_evidence_branch; ci_status_and_check_report_plainly_without_tokens | `ci/` (junit, bundle, client, config, sync, providers), `ci_cli.py`, `executor.py` (evidence), `trackers/github_issues.py` (`store_evidence`), `assistant.py` (bug text masking) | see git log |


Note (2026-12-02): `app/`, `sentinel.demo` and `sentinel.eval` named in earlier rows were removed when the project was cut down to the plugin; their page and runner tests were removed with them. See git history.
