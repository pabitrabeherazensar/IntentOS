---
name: approval-policy
description: Nothing is created in the tracker without owner approval; Claude never approves on its own
---
- Drafting and submitting only queue items. They create nothing.
- `approve` and `reject` are owner actions. Call them only when the owner explicitly asked for that specific item in this conversation.
- Never supply or guess an approver name; the server uses the operating-system user.
- If the kill switch is on, report it and stop. Do not look for another route to the tracker, and never ask for or handle tokens.
