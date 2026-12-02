---
description: OWNER ONLY. Approve or reject one queued draft; a person is asked every time
argument-hint: <item-id> [reject]
---
This is the owner's decision. Do it only when the user typed this command themselves for item `$ARGUMENTS`.

1. Call `list_queue` and show the item so the owner sees what will be created.
2. If the user asked to reject, call `reject`. Otherwise call `approve`. Claude Code will ask the owner to confirm the tool call. Do not try to work around that prompt.
3. If the call is blocked by the kill switch, say so. Do not retry or look for another way to write to the tracker.
