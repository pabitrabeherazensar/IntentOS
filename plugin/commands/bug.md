---
description: Draft a bug from a failed automation run-result file with its screenshot and log
argument-hint: <run.json> [screenshot] [log]
---
Draft a bug from `$ARGUMENTS` (run result JSON, then optional screenshot and log paths).

1. Call the `draft_bug` tool with `run_path`, and `screenshot_path` and `log_path` when given.
2. If the status is `no_bug`, `invalid` or `needs_info`, tell the user the plain reason and stop.
3. If the status is `draft`, show the bug (steps, expected, actual, severity, evidence) and ask whether to edit it (`edit_draft`) or send it (`submit_draft`).
4. Never call `approve` from this command.
