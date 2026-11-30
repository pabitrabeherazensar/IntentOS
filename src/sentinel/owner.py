"""What the owner card does. The card calls this; this calls the executor. No tracker access here."""
import copy

from sentinel.executor import Result


class Owner:
    def __init__(self, queue, executor, project):
        self.queue, self.executor, self.project = queue, executor, project

    def approve(self, item_id: str, approver: str, edits: dict | None = None) -> Result:
        item = self.queue.get(item_id)
        draft = copy.deepcopy(item["draft"])
        if edits:
            draft.update(edits)
        result = self.executor.approve(draft, approver=approver, project=self.project, edited=bool(edits))
        self.queue.mark(item_id, "approved" if result.status == "created" else "duplicate", result.issue_id)
        if result.status == "created" and "calls" in item:
            self.executor.record_cost(self.project, draft["draft_id"], draft["kind"], item["calls"])
        return result

    def reject(self, item_id: str, approver: str) -> None:
        self.executor.reject(self.queue.get(item_id)["draft"], approver=approver, project=self.project)
        self.queue.mark(item_id, "rejected")
