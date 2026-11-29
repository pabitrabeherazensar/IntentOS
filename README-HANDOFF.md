# Handoff pack: start here

This pack lets Claude Code in VS Code pick up the project with full context. Chats on claude.ai do not carry over to Claude Code, so everything it needs is in these files.

## What is inside

| Path | What it is |
| --- | --- |
| `CLAUDE.md` | Project summary, hard rules and working method. Claude Code reads it at the start of each session |
| `docs/rulebook.md` | The full rulebook (version 0.1) |
| `docs/plan.md` | The original four-week implementation plan |
| `docs/one-day-build.md` | Today's scope, hour plan, decisions and exceptions |
| `docs/specs/` | Eleven specs in Given / When / Then. SPEC-11 is a draft and needs your OK |
| `schemas/` | JSON schemas for findings, drafts and automation run results (tested) |

## Set up in five steps

1. Unzip into the root of your repo, so `CLAUDE.md`, `docs/` and `schemas/` sit at the top level.
2. Commit and push: `git add . && git commit -m "Add handoff pack" && git push`.
3. Create a **second, separate GitHub repo** to use as the sandbox tracker. Create a token that can write issues in that repo only. Create a second token for GitHub Models access.
4. Put the tokens in a `.env` file and make sure `.env` is in `.gitignore`. Suggested names: `GITHUB_MODELS_TOKEN`, `SANDBOX_REPO`, `SANDBOX_TOKEN`.
5. Open the repo in VS Code, open the Claude Code panel, and sign in.

## First prompt to paste

> Read CLAUDE.md and docs/one-day-build.md. Use plan mode. Propose only the hour 1 scaffold: repo layout, requirements, CI with schema checks, config, fake LLM and fake tracker, audit log, kill switch and budget wrapper. Build SPEC-06, SPEC-09 and SPEC-10 test-first. Do not start any other spec.

## Prompt for each later spec

> Build SPEC-NN. Read docs/specs/SPEC-NN-*.md and only the rulebook rules it lists. Use plan mode, write the tests first, and commit on branch sentinel/spec-NN-short-name.

## Before you start

- **Confirm the exceptions.** `docs/one-day-build.md` lists five rulebook exceptions (EXC-1 to EXC-5). The lead needs to confirm them, and you record that in the file.
- **Approve or change SPEC-11.** It covers stories drafted from team discussions, which the first ten specs did not.
- **Check free limits.** GitHub Models is rate limited on the free tier, and the budget wrapper (SPEC-10) should pause cleanly when it hits a limit.
