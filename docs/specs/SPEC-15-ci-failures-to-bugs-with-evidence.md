# SPEC-15: CI/CD failed runs become bugs with attached evidence

**Status:** Approved (owner approved the plan that contains this spec, 2026-12-03)
**Priority:** Added after the one-day scope (not P0)
**Epic:** E4 Story and bug agent / E5 Executor
**Rules:** PRN-1, ACT-1, AGT-6, DAT-2, DAT-6, DAT-7, DAT-8, DAT-9, DAT-10, EVD-2, EVD-8, FMT-4, FMT-8, ACT-6, ACT-9, CST-2, AUD-1, AUD-2, RAI-1 (full text in `docs/rulebook.md`, search by rule ID)

## Behaviour

**Given** A project config that names one CI system (GitHub Actions, Azure DevOps, Jenkins or a drop folder)
**When** The user runs a CI sync
**Then** Failed runs are read with read-only calls, each failed test in the JUnit XML becomes a run result, and a bug draft is made through the existing bug path
**And** Only masked drafts and plain statuses come back to Claude Code

**Given** A failed test with no screenshot or no log
**When** The sync runs
**Then** No bug is drafted and the result says which evidence is missing

**Given** Text from a CI failure that contains a name or an email
**When** A draft is made
**Then** The steps, expected and actual text are masked before any model, draft, queue or audit entry

**Given** The same failing test in two runs
**When** Both are drafted
**Then** They carry the same dedupe key, so only one issue can be created

**Given** An approved bug with evidence
**When** The executor creates the issue
**Then** The masked log is stored with the issue and linked in a comment, and the screenshot is stored only when `evidence.attach_screenshots` is on
**And** A failed upload never loses the issue and is audited
**And** A duplicate create uploads nothing, and only the executor uploads evidence

**Given** Sources are not enabled, a wildcard, a missing ID or a missing read token
**When** CI is set up
**Then** Nothing is read and the message says what to fix

## Tests to write first

Name tests after the spec id (SDD-7).

- `test_spec15_junit_failure_becomes_run_result_that_validates`
- `test_spec15_junit_skips_passed_and_skipped_and_parses_expected_actual`
- `test_spec15_junit_rejects_doctype_and_oversized_files`
- `test_spec15_steps_come_from_output_or_fall_back_to_test_name`
- `test_spec15_screenshot_matched_by_attachment_marker_or_name`
- `test_spec15_failure_without_screenshot_or_log_is_reported_not_drafted`
- `test_spec15_github_actions_reads_failed_runs_artifacts_and_logs`
- `test_spec15_azure_devops_reads_failed_builds_and_artifacts`
- `test_spec15_jenkins_reads_failed_builds_and_artifacts`
- `test_spec15_folder_provider_reads_junit_and_screenshots`
- `test_spec15_zip_reading_is_in_memory_capped_and_filtered`
- `test_spec15_ci_calls_are_get_only`
- `test_spec15_config_rejects_wildcards_and_missing_ids_and_is_off_by_default`
- `test_spec15_bug_text_fields_are_masked_before_draft`
- `test_spec15_sync_ci_drafts_masked_bugs_and_skips_seen_runs`
- `test_spec15_sync_ci_stops_at_budget`
- `test_spec15_same_failing_test_across_runs_gives_one_dedupe_key`
- `test_spec15_approved_bug_attaches_masked_log_and_links_in_comment`
- `test_spec15_screenshots_are_not_uploaded_unless_enabled`
- `test_spec15_evidence_failure_keeps_the_issue_and_is_audited`
- `test_spec15_duplicate_create_uploads_no_evidence`
- `test_spec15_only_executor_uploads_evidence`
- `test_spec15_evidence_paths_outside_evidence_dir_are_refused`
- `test_spec15_github_tracker_stores_evidence_on_an_evidence_branch`
- `test_spec15_ci_status_and_check_report_plainly_without_tokens`

## Implementation notes

- JUnit XML has no steps or expectations. Steps come from the test's printed output when it looks like steps; expected comes from "expected ... but was ..." messages. Bug quality depends on how much the tests print.
- Read-only CI token in `SENTINEL_CI_TOKEN` (Jenkins also `SENTINEL_CI_USER`), never in config, repo or logs. The CI client has only GET (DAT-6).
- GitHub has no REST upload for issue attachments, so evidence goes to a `sentinel-evidence` branch of the sandbox repo and is linked from an issue comment. Only the executor writes it (AGT-6).
- Screenshots cannot be masked yet (no image redaction), so they are off by default. Turning `attach_screenshots` on is recorded in the audit log. Proposed exception EXC-10.
- Built against the public API documentation with fake HTTP; not verified against a real GitHub Actions, Azure DevOps or Jenkins.
- Shares the SPEC-14 branch at the owner's request (proposed exception EXC-11).

## Done when

- [ ] Every Given / When / Then line has a passing test
- [ ] Output validates against the schema where one applies
- [ ] The action or decision is written to the audit log
- [ ] The commit message lists SPEC-15 and the rule IDs above
