"""Read and write task records for one project. Status changes go through the transition engine."""

from __future__ import annotations

import json
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any

from checker.constants import ACTIVE_PROJECT_ID, POLICY_MAX_ATTEMPTS
from checker.validate import check_control_tree
from store.edges import ALLOWED_EDGES
from store.errors import StoreError, TaskNotFound
from store.persistence import atomic_write_text

_FORBIDDEN_TARGETS = frozenset({"VERIFIED", "ACCEPTED"})
_TASK_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$")


class ControlStore:
    def __init__(self, root: Path, project_id: str = ACTIVE_PROJECT_ID) -> None:
        self.root = Path(root)
        self.project_id = project_id

    def read_task(self, task_id: str) -> dict[str, Any]:
        tasks = self._valid_tasks()
        for record in tasks:
            if record.get("taskId") == task_id:
                return record
        raise TaskNotFound(task_id)

    def list_tasks(self) -> list[dict[str, Any]]:
        tasks = self._valid_tasks()
        return sorted(tasks, key=lambda item: str(item.get("taskId")))

    def create_task(
        self,
        *,
        task_id: str,
        intake_id: str,
        objective: str,
        scope: str,
        exclusions: str,
        owner: str,
        depends_on: list[str],
        allowed_paths: list[str],
        acceptance: str,
        verification_method: str,
        actor: str,
        at: str,
        max_attempts: int = POLICY_MAX_ATTEMPTS,
        required_predecessor_status: str | None = "VERIFIED",
        predecessor_override_reason: str | None = None,
    ) -> dict[str, Any]:
        self._require_task_id(task_id)
        if self._path_for(task_id).exists():
            raise StoreError.single("taskId", "task-id", "taskId already exists")
        for name, value in (
            ("intakeId", intake_id),
            ("objective", objective),
            ("scope", scope),
            ("exclusions", exclusions),
            ("owner", owner),
            ("acceptance", acceptance),
            ("verificationMethod", verification_method),
            ("actor", actor),
            ("at", at),
        ):
            if not isinstance(value, str) or not value.strip():
                raise StoreError.single(name, "schema-required", "required field is missing")
        if not isinstance(depends_on, list) or not isinstance(allowed_paths, list):
            raise StoreError.single("dependsOn", "schema-type", "dependsOn and allowedPaths must be arrays")
        record: dict[str, Any] = {
            "projectId": self.project_id,
            "taskId": task_id,
            "intakeId": intake_id,
            "objective": objective,
            "scope": scope,
            "exclusions": exclusions,
            "owner": owner,
            "dependsOn": list(depends_on),
            "allowedPaths": list(allowed_paths),
            "acceptance": acceptance,
            "verificationMethod": verification_method,
            "status": "PENDING",
            "maxAttempts": max_attempts,
            "transitions": [
                {
                    "from": None,
                    "to": "PENDING",
                    "at": at,
                    "actor": actor,
                    "taskId": task_id,
                    "reason": "created",
                    "outcome": "created",
                }
            ],
            "attempts": [],
            "contractVersions": [
                {
                    "at": at,
                    "actor": actor,
                    "taskId": task_id,
                    "outcome": "contract",
                    "objective": objective,
                    "scope": scope,
                    "exclusions": exclusions,
                    "dependsOn": list(depends_on),
                    "allowedPaths": list(allowed_paths),
                    "acceptance": acceptance,
                    "verificationMethod": verification_method,
                }
            ],
        }
        if required_predecessor_status is not None:
            record["requiredPredecessorStatus"] = required_predecessor_status
            record["contractVersions"][0]["requiredPredecessorStatus"] = required_predecessor_status
        if predecessor_override_reason:
            record["predecessorOverrideReason"] = predecessor_override_reason
            record["contractVersions"][0]["predecessorOverrideReason"] = predecessor_override_reason
        return self.commit_task(record)

    def write_task(self, record: dict[str, Any], *, actor: str) -> dict[str, Any]:
        if not isinstance(record, dict):
            raise StoreError.single("$", "schema-type", "record must be a JSON object")
        if not isinstance(actor, str) or not actor.strip():
            raise StoreError.single("actor", "schema-required", "required field is missing")
        if record.get("projectId") != self.project_id:
            raise StoreError.single("projectId", "project-id", "projectId does not match the active project")
        task_id = record.get("taskId")
        if not isinstance(task_id, str):
            raise StoreError.single("taskId", "schema-type", "field must be a non-empty string")
        existing = self.read_task(task_id)
        if record.get("status") != existing.get("status"):
            raise StoreError.single("status", "status-guard", "status changes go through the transition engine")
        if record.get("transitions") != existing.get("transitions"):
            raise StoreError.single("transitions", "status-guard", "transitions change only through the transition engine")
        if record.get("attempts") != existing.get("attempts"):
            raise StoreError.single("attempts", "status-guard", "attempts change only through the transition engine")
        if record.get("dependsOn") != existing.get("dependsOn"):
            raise StoreError.single("dependsOn", "worker-authority", "this write path cannot change the dependency graph")
        return self.commit_task(record)

    def commit_task(self, record: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(record, dict):
            raise StoreError.single("$", "schema-type", "record must be a JSON object")
        if record.get("projectId") != self.project_id:
            raise StoreError.single("projectId", "project-id", "projectId does not match the active project")
        task_id = record.get("taskId")
        if not isinstance(task_id, str) or _TASK_ID.fullmatch(task_id) is None:
            raise StoreError.single("taskId", "schema-type", "taskId is not a safe record name")
        path = self._path_for(task_id)
        existing = self._read_if_present(path)
        status = record.get("status")
        if existing is None and status != "PENDING":
            raise StoreError.single("status", "task-status", "a new task starts at PENDING")
        if existing is not None:
            self._guard_history(existing, record)
        previous = path.read_bytes() if path.exists() else None
        staging = self._stage(record)
        try:
            report = check_control_tree(staging, self.project_id)
            if not report.ok:
                raise StoreError(report)
            text = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
            try:
                atomic_write_text(path, text)
            except OSError as error:
                raise StoreError.single("$", "io", "record could not be written") from error
            try:
                reread = json.loads(path.read_text(encoding="utf-8"))
                confirmed = check_control_tree(self.root, self.project_id)
                if reread != record or not confirmed.ok:
                    self._restore(path, previous)
                    if not confirmed.ok:
                        raise StoreError(confirmed)
                    raise StoreError.single("$", "read-back", "the record read back did not match the write")
            except StoreError:
                raise
            except Exception as error:
                self._restore(path, previous)
                raise StoreError.single("$", "read-back", "the written record could not be read back") from error
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        return reread

    def _guard_history(self, existing: dict[str, Any], record: dict[str, Any]) -> None:
        if record.get("dependsOn") != existing.get("dependsOn"):
            raise StoreError.single("dependsOn", "worker-authority", "this write path cannot change the dependency graph")
        same_state = (
            record.get("status") == existing.get("status")
            and record.get("transitions") == existing.get("transitions")
            and record.get("attempts") == existing.get("attempts")
        )
        if same_state:
            return
        old = existing.get("status")
        new = record.get("status")
        if new in _FORBIDDEN_TARGETS:
            raise StoreError.single("status", "status-guard", "this API cannot set VERIFIED or ACCEPTED")
        if (old, new) not in ALLOWED_EDGES:
            raise StoreError.single("status", "transition", "transition is not allowed")
        old_transitions = existing.get("transitions")
        new_transitions = record.get("transitions")
        if (
            not isinstance(old_transitions, list)
            or not isinstance(new_transitions, list)
            or new_transitions[:-1] != old_transitions
            or len(new_transitions) != len(old_transitions) + 1
        ):
            raise StoreError.single("transitions", "transition", "transitions are append-only")
        last = new_transitions[-1]
        if not isinstance(last, dict) or last.get("from") != old or last.get("to") != new:
            raise StoreError.single("transitions", "transition", "the new transition does not match the status change")
        for name in ("at", "actor", "reason", "taskId", "outcome"):
            value = last.get(name)
            if not isinstance(value, str) or not value.strip():
                raise StoreError.single(name, "schema-required", "required field is missing")
        old_attempts = existing.get("attempts")
        new_attempts = record.get("attempts")
        if not isinstance(old_attempts, list) or not isinstance(new_attempts, list):
            raise StoreError.single("attempts", "schema-type", "attempts must be an array")
        if new == "IN_PROGRESS":
            if new_attempts[:-1] != old_attempts or len(new_attempts) != len(old_attempts) + 1:
                raise StoreError.single("attempts", "attempt-index", "an attempt cannot replace earlier attempts")
        elif new == "BLOCKED":
            if not old_attempts or len(new_attempts) != len(old_attempts) or new_attempts[:-1] != old_attempts[:-1]:
                raise StoreError.single("attempts", "attempt-index", "failure keeps the existing attempts")
            closed = new_attempts[-1]
            previous = old_attempts[-1]
            if not isinstance(closed, dict) or not isinstance(previous, dict):
                raise StoreError.single("attempts", "schema-type", "attempt must be an object")
            if closed.get("outcome") != "failed" or not isinstance(closed.get("cause"), str) or not str(closed.get("cause")).strip():
                raise StoreError.single("cause", "schema-required", "a failed attempt stores a cause")
            for key, value in previous.items():
                if key != "outcome" and closed.get(key) != value:
                    raise StoreError.single("attempts", "attempt-index", "failure keeps the existing attempts")
        elif new_attempts != old_attempts:
            raise StoreError.single("attempts", "attempt-index", "an attempt cannot replace earlier attempts")

    def _valid_tasks(self) -> list[dict[str, Any]]:
        report = check_control_tree(self.root, self.project_id)
        if not report.ok:
            raise StoreError(report)
        records: list[dict[str, Any]] = []
        directory = self.root / "tasks"
        if not directory.is_dir():
            return records
        for path in sorted(directory.glob("*.json")):
            try:
                value = json.loads(path.read_text(encoding="utf-8"))
            except json.JSONDecodeError as error:
                raise StoreError.single("$", "json-parse", "JSON parse failed") from error
            if isinstance(value, dict):
                records.append(value)
        return records

    def _stage(self, record: dict[str, Any]) -> Path:
        staging = Path(tempfile.mkdtemp(prefix="control-stage-"))
        policy = self.root / "policy.json"
        if policy.is_file():
            shutil.copy2(policy, staging / "policy.json")
        for name in ("tasks", "dispatch", "qa"):
            source = self.root / name
            if source.is_dir():
                shutil.copytree(source, staging / name)
        tasks = staging / "tasks"
        tasks.mkdir(exist_ok=True)
        target = tasks / f"{record['taskId']}.json"
        target.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return staging

    def _read_if_present(self, path: Path) -> dict[str, Any] | None:
        if not path.exists():
            return None
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise StoreError.single(str(path), "json-parse", "JSON parse failed") from error
        if not isinstance(value, dict):
            raise StoreError.single(str(path), "schema-type", "record must be a JSON object")
        return value

    def _path_for(self, task_id: str) -> Path:
        self._require_task_id(task_id)
        return self.root / "tasks" / f"{task_id}.json"

    def _require_task_id(self, task_id: str) -> None:
        if not isinstance(task_id, str) or _TASK_ID.fullmatch(task_id) is None:
            raise StoreError.single("taskId", "schema-type", "taskId is not a safe record name")

    def _restore(self, path: Path, previous: bytes | None) -> None:
        if previous is None:
            if path.exists():
                path.unlink()
            return
        atomic_write_text(path, previous.decode("utf-8"))
