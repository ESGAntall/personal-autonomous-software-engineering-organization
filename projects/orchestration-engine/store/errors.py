"""Store failures. The text is the checker message, never the record body."""

from checker.report import Issue, Report


class StoreError(Exception):
    def __init__(self, report: Report) -> None:
        self.report = report
        self.errors = list(report.errors)
        super().__init__(
            "; ".join(f"{item.field}: {item.message}" for item in self.errors)
        )

    @classmethod
    def single(cls, field_name: str, rule: str, message: str) -> "StoreError":
        report = Report()
        report.add("", field_name, rule, message)
        return cls(report)

    def rules(self) -> set[str]:
        return {item.rule for item in self.errors}


class TaskNotFound(StoreError):
    def __init__(self, task_id: str) -> None:
        report = Report()
        report.add(task_id, "taskId", "task-missing", "task was not found")
        super().__init__(report)
        self.task_id = task_id


def issues_text(issues: list[Issue]) -> str:
    return "; ".join(f"{item.field}: {item.message}" for item in issues)
