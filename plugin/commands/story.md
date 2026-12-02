---
description: Draft a Given/When/Then story from a saved discussion file (masked before any model)
argument-hint: <path-to-discussion-file>
---
Draft a story from the discussion file `$ARGUMENTS`.

1. Call the `draft_story` tool of the sentinel server with that path. Never paste the discussion text into this chat; only a file path is allowed, so the server masks it first.
2. If the status is `needs_info`, show the question to the user and stop. Do not invent a requirement.
3. If the status is `draft`, show the draft (title, Given/When/Then, source, open questions, classification) and ask whether to edit it (`edit_draft`) or send it (`submit_draft`).
4. Never call `approve` from this command.
