# Testing Sentinel on a live project

Use this when the data and access are in hand. Work top to bottom and tick each box. Stop at the first step that fails and use the troubleshooting table at the end.

Everything here was built and tested against fakes. Teams, Outlook, GitHub Actions, Azure DevOps, Jenkins and GitHub Models have **never been run for real**, so expect small fixes. Write down what you find in section 11.

## 0. Collect this first

| What | Needed for | Where it goes |
| --- | --- | --- |
| Lead's OK on exceptions EXC-8, EXC-9, EXC-10, EXC-11 (`docs/one-day-build.md`) | Any real data | Written record |
| Client consent and the owner's agreement to a shadow run (rule DAT-10) | Any real client data | Written record |
| Sandbox GitHub repo, **private**, separate from this repo | Creating issues and evidence | `tracker.sandbox_repo` |
| Write token for that sandbox repo only (issues and contents) | Approve step | `.env`: `SANDBOX_TRACKER_WRITE_TOKEN` |
| Model access: GitHub Models token, or an Azure OpenAI client (not built yet) | Real drafts | `.env`: `GITHUB_MODELS_TOKEN`, `SENTINEL_LLM=github` |
| The project's SOW clauses, backlog, sprint history (masked or synthetic until DAT-10 is done) | Checking against the contract | `.sentinel/baseline/` |
| **Teams:** tenant ID, app (client) ID, team ID and channel ID of each opted-in channel | Teams source | `sources:` in the config |
| **Outlook:** shared project mailbox address and folder | Mail source | `sources.mail` |
| A test user who is in those teams and has the shared mailbox | Sign-in | Entra ID |
| App registration with public client flows on, delegated read permissions, admin consent (README, "Connect Teams and Outlook") | Teams and Outlook | Entra ID |
| **CI:** which system (GitHub Actions, Azure DevOps, Jenkins, or a folder), repo and workflow, or organization, project and pipeline id, or Jenkins url and job | CI source | `ci:` in the config |
| Read-only CI token (Jenkins also a user name) | CI source | `.env`: `SENTINEL_CI_TOKEN`, `SENTINEL_CI_USER` |
| A pipeline that publishes one artifact `test-results` with JUnit XML and screenshots | Bugs with evidence | CI pipeline |

Never paste a token into Claude Code or any chat. Tokens live only in `.env`, which is git-ignored.

## 1. Check the install

- [ ] `py -m pip install -e ".[plugin]"` and `py -m spacy download en_core_web_sm`
- [ ] The Python `Scripts` folder is on PATH, then restart Claude Code. These must be found: `sentinel-mcp`, `sentinel-hook`, `sentinel-init`, `sentinel-graph-login`, `sentinel-graph-check`, `sentinel-ci-check`
- [ ] `py -m pytest -q` shows all tests passing (183 at the last run)

## 2. Install the plugin in the project

- [ ] In Claude Code: `/plugin marketplace add <path to your IntentOS folder, or owner/repo>` then `/plugin install sentinel@intentos`. The plugin lives on branch `sentinel/spec-14-teams-outlook` until it is merged into `main`, so use a local checkout of that branch. Installing straight from a branch name is untested.
- [ ] `/sentinel:init` creates `.sentinel/` in the project. The kill switch starts **on**.
- [ ] The Sentinel tools appear (12 of them, including `sync_sources` and `sync_ci`).

## 3. Fill the baseline

Edit the files in `.sentinel/baseline/`. The shapes match `data/synthetic/`.

- [ ] `sow.json`: `{"project_id": "...", "clauses": [{"id": "C-01", "kind": "inclusion", "title": "...", "text": "..."}]}`. `kind` is `inclusion` or `exclusion`.
- [ ] `backlog.json`: `{"project_id": "...", "stories": [{"id": "S-01", "title": "...", "clause": "C-01", "status": "done"}]}`. `status` is `done` or `open`.
- [ ] `sprints.json`: `{"sprints": [{"id": "SP-1", "items": [{"id": "SP1-01", "title": "...", "area": "...", "cycle_days": 3}]}]}`. Used for the effort estimate.
- [ ] `.sentinel/config/project.yaml`: set `tracker.sandbox_repo` and keep `kill_switch: true` for now.

An empty baseline works but only produces open questions.

## 4. Set the model

- [ ] Put `GITHUB_MODELS_TOKEN` and `SENTINEL_LLM=github` in `.env`.
- [ ] Test it once. If the reply is just "OK" or an error about a non-JSON reply, the network proxy is blocking `models.github.ai`. Ask IT to allow it, use another network, or add an Azure OpenAI client. Until then the plugin uses the offline scripted model, which only understands the synthetic demo examples and will not handle real text.

## 5. Story from a discussion file

- [ ] Save a real or masked discussion as a text file. **Pass the file path, never paste the text.**
- [ ] `/sentinel:story <file>`
- Expect: a draft with Given / When / Then, a source, and whether it is new scope or already in scope; or a plain question if the text is vague.
- [ ] A vague file ("make it better") must ask a question and invent nothing.
- [ ] No raw names or emails appear in the output (see section 10).

## 6. Bug from a run file (manual)

- [ ] `/sentinel:bug <run.json> <screenshot> <log>` using a failed run in the `schemas/run-result.v1.json` shape.
- Expect: a bug draft with steps, expected, actual, severity and two evidence files. A passed run gives no bug. A file that is not valid says so plainly.

## 7. Teams and Outlook (read-only)

- [ ] Fill `sources:` (tenant_id, client_id, `teams`, `mail`) and set `enabled: true`.
- [ ] `sentinel-graph-login` and follow the device-code prompt in the terminal.
- [ ] `sentinel-graph-check`. It lists your teams and channels with their IDs, then each configured source must say **OK**.
- [ ] `/sentinel:sync`
- Expect: drafts from new threads, each with a link to the source message. Run it again: already handled threads are skipped.
- [ ] Confirm it refuses a wildcard, a chat, and your own personal mailbox. Only opted-in channels and the shared mailbox are read.

## 8. CI/CD failed runs

- [ ] Fill `ci:` for your provider and set `enabled: true`. Put `SENTINEL_CI_TOKEN` (and `SENTINEL_CI_USER` for Jenkins) in `.env`.
- [ ] Make sure at least one run has failed and published the `test-results` artifact.
- [ ] `sentinel-ci-check` prints each recent failed run with counts: failed tests and how many have a screenshot.
- [ ] `/sentinel:ci`
- Expect: a bug draft per failed test that has a screenshot and a log. A failed test with no screenshot is reported as `needs_evidence` and not drafted.
- No other CI? Copy the JUnit XML, screenshots and a log into a folder, set `provider: folder`, and point `folder.path` at it.

## 9. Approve and check the evidence

- [ ] Send a draft for approval (`submit_draft`) and list the queue with `/sentinel:queue`.
- [ ] Turn the kill switch **off** in `.sentinel/config/project.yaml` (`kill_switch: false`).
- [ ] The owner runs `/sentinel:approve <id>`. Claude Code **must ask a person to confirm**. If it does not, stop: an allow rule is bypassing the approval.
- Expect: one issue in the sandbox repo labelled `AI-generated` (and `automation-found` for bugs). For a bug: a comment with links to the masked log, and a `sentinel-evidence` branch in the sandbox repo holding it.
- [ ] Approve the same item again: no second issue.
- [ ] Turn the kill switch **on** and try again: it must be blocked.
- [ ] Screenshots are **not** attached by default. If you set `evidence.attach_screenshots: true`, confirm first that the test environment shows no personal data.

## 10. Safety checks

Run these after the tests above and keep the output.

- [ ] Search the audit and queue files for raw names and emails. They must find nothing:
  - PowerShell: `Select-String -Path .sentinel\audit\* -Pattern '@', 'your-client-name' -SimpleMatch`
  - Look at `.sentinel\audit\audit.jsonl` too: every input, output, decision and action is recorded, text is masked, and no token appears.
- [ ] A prompt containing an email or a known name is blocked by the prompt hook. Add your real client and team names to `src/sentinel/guardrails/denylist.py` first; the list currently holds only the synthetic names.
- [ ] No token or ID secret is in any committed file: `git status` shows `.env` as untracked or ignored.
- [ ] The sandbox repo's own issue list was the only place issues were created; this repo's issues are untouched.

To run a sync again from scratch, delete `.sentinel/audit/sync_state.json` (Teams and Outlook) or `ci_state.json` (CI). `queue.json` holds pending items.

## 11. Record the result

For each section write: passed, failed, or skipped, the date, who ran it, and what you saw. Copy anything unexpected, with the exact message, into a note for the build team. Then ask the lead to confirm EXC-8 to EXC-11 before using real client data.

## Troubleshooting

| You see | Meaning and fix |
| --- | --- |
| `sentinel-mcp` or `sentinel-hook` not found | The Python `Scripts` folder is not on PATH. Add it and restart Claude Code. |
| "You are not signed in to Microsoft 365" | Run `sentinel-graph-login` in a terminal. |
| "Set sources.tenant_id and sources.client_id" | Fill the IDs in the config before signing in. |
| "Access denied ... admin consent ... member of the team" (403) | Admin consent is missing, the user is not in the team, or has no access to the shared mailbox. |
| "Not found ... check the IDs" (404) | A team, channel, mailbox or folder ID is wrong. `sentinel-graph-check` lists the real ones. |
| "personal mailbox ... excluded" | The mailbox is the signed-in user's own. Use a shared project mailbox. |
| "wildcards are not allowed" | Name each channel, repo, job or mailbox explicitly. |
| "Set SENTINEL_CI_TOKEN" | Put a read-only CI token in `.env`. |
| "The CI system rejected the token" (401 or 403) | The token is wrong, expired, or has no read access. |
| "No 'test-results' artifact on this run" | The pipeline did not publish the artifact, or it expired. |
| `needs_evidence`, "No screenshot found" | Name the screenshot after the test, or print `[[ATTACHMENT|file.png]]` in the test output. |
| "The kill switch is on" or blocked | Intended. Turn it off in the config only when you are ready to create issues. |
| "This run has used its model budget and is paused" | The per-run cap was reached. Raise `budget.max_calls` in the config, or wait. |
| Drafts say "could not tie this to the contract" | The baseline has no matching clause (or is empty). This is correct behaviour: it asks instead of inventing a requirement. |
| Model reply is "OK" or not JSON | The network proxy blocks GitHub Models. See section 4. |
| Presidio or spaCy error about `en_core_web_sm` | Run `py -m spacy download en_core_web_sm`. |
| Evidence comment missing but the issue exists | The upload failed (audited as `evidence_failed`). Check the write token has contents access to the sandbox repo. |
