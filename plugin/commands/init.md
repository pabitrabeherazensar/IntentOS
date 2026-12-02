---
description: Set up the .sentinel folder (config, baseline, audit) in this project
---
Run `sentinel-init "$CLAUDE_PROJECT_DIR"` with the shell tool. It creates `.sentinel/` with the kill switch ON and empty baseline files, and never overwrites existing files. Then tell the user to:
1. Fill `.sentinel/baseline/sow.json` and `backlog.json` with masked or synthetic data.
2. Set `tracker.sandbox_repo` in `.sentinel/config/project.yaml` to a separate sandbox repo.
3. Put the tokens in `.env` (never in chat) and turn the kill switch off only when ready.
