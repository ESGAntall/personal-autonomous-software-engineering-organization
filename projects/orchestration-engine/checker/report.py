"""Validation report. Messages must not echo secret material."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Issue:
    path: str
    field: str
    rule: str
    message: str

    def as_dict(self) -> dict[str, str]:
        return {
            "path": self.path,
            "field": self.field,
            "rule": self.rule,
            "message": self.message,
        }


@dataclass
class Report:
    errors: list[Issue] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def add(self, path: str, field_name: str, rule: str, message: str) -> None:
        self.errors.append(Issue(path, field_name, rule, message))

    def as_dict(self) -> dict[str, object]:
        return {"ok": self.ok, "errors": [item.as_dict() for item in self.errors]}
