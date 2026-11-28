"""Prepare a dispatch and record an invocation the orchestrator already received.

This module does not call a subagent. The jsonl line remains the approved invocation record.
The packet holds the work order and tracking fields that the line schema does not contain.
"""

from __future__ import annotations

import json
import shutil
import tempfile
from pathlib import Path
from typing import Any

from checker.constants import DISPATCH_KEYS, WORKER_OWNERS
from checker.validate import check_control_tree
from dispatcher.ownership import classify_changes
from planning.records import read_record, require_id, require_text, write_record
from store.control import ControlStore
from store.errors import StoreError
from store.transitions import TransitionEngine

_OPEN = {"prepared", "invocation-pending", "invoked", "completion-pending"}
_REPORT = (
    "Report the result and the evidence. An invocation is not task completion. "
    "Do not set VERIFIED or ACCEPTED."
)


class Dispatcher:
    def __init__(self, store: ControlStore) -> None:
        self.store = store
        self.engine = TransitionEngine(store)

    def prepare_dispatch(self, task_id: str, agent_role: str, actor: str, at: str) -> dict[str, Any]:
        require_id(task_id, "taskId")
        require_text(actor, "actor")
        require_text(at, "at")
        if agent_role not in WORKER_OWNERS and agent_role != "main-agent":
            raise StoreError.single("agentRole", "owner", "agent role is not allow-listed")
        task = self.store.read_task(task_id)
        if task.get("projectId") != self.store.project_id:
            raise StoreError.single("projectId", "project-id", "projectId does not match the active project")
        if task.get("status") != "PENDING":
            raise StoreError.single("status", "task-status", "only a PENDING task can be prepared")
        self._reject_open_dispatch(task_id)
        contract = self._contract(task_id)
        if contract.get("actionClass") in ("external", "spend", "production"):
            raise StoreError.single("actionClass", "denied-action", "paid, external, or production work is refused")
        version = len(task.get("contractVersions") or [])
        if version < 1 or contract.get("contractVersion") != version:
            raise StoreError.single("contractVersion", "contract-version", "contract version does not match the task")
        proposed = self.engine.preview(
            task_id,
            to="IN_PROGRESS",
            actor=actor,
            reason="dispatch-prepared",
            outcome="eligible",
            at=at,
            action_class=str(contract.get("actionClass") or "local"),
        )
        report = _check_proposed(self.store, proposed)
        if not report.ok:
            raise StoreError(report)
        dispatch_id = f"dispatch-{task_id}-{len(self.list_dispatches(task_id)) + 1}"
        require_id(dispatch_id, "dispatchId")
        packet = {
            "recordType": "dispatch-packet",
            "projectId": self.store.project_id,
            "taskId": task_id,
            "dispatchId": dispatch_id,
            "contractVersion": version,
            "agentRole": agent_role,
            "objective": contract["objective"],
            "scope": contract["scope"],
            "exclusions": contract["exclusions"],
            "input": contract["input"],
            "expectedOutput": contract["expectedOutput"],
            "allowedPaths": contract["allowedPaths"],
            "dependsOn": contract["dependsOn"],
            "dependencyReasons": contract.get("dependencyReasons") or {},
            "dependencyEvidence": self._dependency_evidence(contract.get("dependsOn") or []),
            "acceptance": contract["acceptance"],
            "verificationMethod": contract["verificationMethod"],
            "constraints": contract.get("constraints") or "",
            "risk": contract.get("risk") or "",
            "actionClass": contract.get("actionClass") or "local",
            "reportInstructions": _REPORT,
            "status": "prepared",
            "invocationId": None,
            "result": None,
            "evidence": None,
            "ownershipReview": None,
            "actor": actor,
            "at": at,
            "history": [{"status": "prepared", "at": at, "actor": actor}],
            "cursorEnforcesOwnership": False,
        }
        saved = write_record(self._packet_path(dispatch_id), packet)
        if self.store.read_task(task_id).get("status") != "PENDING":
            raise StoreError.single("status", "dispatch-inconsistent", "prepare changed the task status")
        return saved

    def record_invocation(self, dispatch_id: str, invocation_id: str, actor: str, at: str) -> dict[str, Any]:
        require_id(dispatch_id, "dispatchId")
        require_text(invocation_id, "invocationId")
        require_text(actor, "actor")
        require_text(at, "at")
        packet = self.read_dispatch(dispatch_id)
        if packet.get("status") != "prepared":
            raise StoreError.single("status", "dispatch-state", "invocation requires a prepared dispatch")
        if packet.get("agentRole") not in WORKER_OWNERS:
            raise StoreError.single("agentRole", "dispatch-evidence", "a subagent role is required before an invocation id is stored")
        task = self.store.read_task(packet["taskId"])
        if task.get("status") != "PENDING":
            raise StoreError.single("status", "task-status", "the task is no longer PENDING")
        if len(task.get("contractVersions") or []) != packet.get("contractVersion"):
            raise StoreError.single("contractVersion", "contract-version", "contract version does not match the task")
        self._reject_reused_invocation(invocation_id)
        line = {
            "projectId": self.store.project_id,
            "taskId": packet["taskId"],
            "at": at,
            "actor": actor,
            "outcome": "invoked",
            "invoked": True,
            "invocationId": invocation_id,
        }
        if set(line) != DISPATCH_KEYS:
            raise StoreError.single("dispatch", "schema-additional", "dispatch line fields do not match the schema")
        report = _check_with_line(self.store, line)
        if not report.ok:
            raise StoreError(report)
        pending = _with_history(packet, "invocation-pending", actor, at)
        pending["invocationId"] = invocation_id
        write_record(self._packet_path(dispatch_id), pending)
        try:
            _append_line(self.store, line)
            self.engine.transition(
                packet["taskId"],
                to="IN_PROGRESS",
                actor=actor,
                reason="invocation-recorded",
                outcome="started",
                at=at,
                action_class=str(packet.get("actionClass") or "local"),
            )
        except StoreError as error:
            raise StoreError.single("dispatch", "dispatch-inconsistent", "invocation was not finished") from error
        invoked = _with_history(pending, "invoked", actor, at)
        saved = write_record(self._packet_path(dispatch_id), invoked)
        assessment = self.assess_dispatch(dispatch_id)
        if not assessment["consistent"]:
            raise StoreError.single("dispatch", "dispatch-inconsistent", "dispatch and task state do not agree")
        return saved

    def record_completion(
        self,
        dispatch_id: str,
        result: dict[str, Any],
        evidence: str,
        actor: str,
        at: str,
        changed_paths: list[str] | None = None,
    ) -> dict[str, Any]:
        packet = self._open_invocation(dispatch_id, actor, at)
        if not isinstance(result, dict):
            raise StoreError.single("result", "schema-type", "result must be an object")
        if result.get("outcome") in ("VERIFIED", "ACCEPTED"):
            raise StoreError.single("status", "status-guard", "this API cannot set VERIFIED or ACCEPTED")
        if result.get("taskId") != packet["taskId"] or result.get("contractVersion") != packet["contractVersion"]:
            raise StoreError.single("result", "contract-version", "result does not match the dispatch contract")
        if result.get("outcome") != "success":
            raise StoreError.single("result", "dispatch-state", "completion requires a success result")
        require_text(evidence, "evidence")
        ownership = classify_changes(list(packet.get("allowedPaths") or []), list(changed_paths or []))
        if ownership["outside"]:
            raise StoreError.single("allowedPaths", "path-outside", "a change is outside the owned paths")
        finishing = _with_history(packet, "completion-pending", actor, at)
        finishing["result"] = {"outcome": "success", "taskId": packet["taskId"], "contractVersion": packet["contractVersion"]}
        finishing["evidence"] = evidence
        finishing["ownershipReview"] = ownership
        write_record(self._packet_path(dispatch_id), finishing)
        try:
            self.engine.transition(
                packet["taskId"],
                to="IMPLEMENTED",
                actor=actor,
                reason="dispatch-completed",
                outcome="implemented",
                at=at,
                review_id=dispatch_id,
            )
        except StoreError as error:
            raise StoreError.single("dispatch", "dispatch-inconsistent", "completion was not finished") from error
        done = _with_history(finishing, "completed", actor, at)
        return write_record(self._packet_path(dispatch_id), done)

    def record_failure(
        self,
        dispatch_id: str,
        reason: str,
        evidence: str,
        actor: str,
        at: str,
    ) -> dict[str, Any]:
        packet = self._open_invocation(dispatch_id, actor, at)
        require_text(reason, "reason")
        require_text(evidence, "evidence")
        finishing = _with_history(packet, "completion-pending", actor, at)
        finishing["result"] = {"outcome": "failure", "taskId": packet["taskId"], "contractVersion": packet["contractVersion"]}
        finishing["evidence"] = evidence
        write_record(self._packet_path(dispatch_id), finishing)
        try:
            self.engine.transition(
                packet["taskId"],
                to="BLOCKED",
                actor=actor,
                reason=reason,
                outcome="blocked",
                at=at,
                cause=reason,
            )
        except StoreError as error:
            raise StoreError.single("dispatch", "dispatch-inconsistent", "failure was not finished") from error
        failed = _with_history(finishing, "failed", actor, at)
        return write_record(self._packet_path(dispatch_id), failed)

    def read_dispatch(self, dispatch_id: str) -> dict[str, Any]:
        require_id(dispatch_id, "dispatchId")
        return read_record(self._packet_path(dispatch_id))

    def list_dispatches(self, task_id: str | None = None) -> list[dict[str, Any]]:
        directory = self.store.root / "dispatch" / "packets"
        if not directory.is_dir():
            return []
        found: list[dict[str, Any]] = []
        for path in sorted(directory.glob("*.json")):
            record = read_record(path)
            if task_id is None or record.get("taskId") == task_id:
                found.append(record)
        return found

    def assess_dispatch(self, dispatch_id: str) -> dict[str, Any]:
        packet = self.read_dispatch(dispatch_id)
        task = self.store.read_task(packet["taskId"])
        lines = _lines(self.store, packet["taskId"])
        matched = [
            line
            for line in lines
            if line.get("invoked") is True and line.get("invocationId") == packet.get("invocationId")
        ]
        status = packet.get("status")
        consistent = False
        if status == "prepared":
            consistent = task.get("status") == "PENDING" and not matched
        elif status == "invoked":
            consistent = task.get("status") == "IN_PROGRESS" and len(matched) == 1
        elif status == "completed":
            consistent = task.get("status") == "IMPLEMENTED" and len(matched) == 1
        elif status == "failed":
            consistent = task.get("status") == "BLOCKED" and len(matched) == 1
        return {
            "dispatchId": dispatch_id,
            "dispatchStatus": status,
            "taskStatus": task.get("status"),
            "consistent": consistent,
            "attemptCount": len(task.get("attempts") or []),
            "contractVersion": packet.get("contractVersion"),
        }

    def _open_invocation(self, dispatch_id: str, actor: str, at: str) -> dict[str, Any]:
        require_id(dispatch_id, "dispatchId")
        require_text(actor, "actor")
        require_text(at, "at")
        packet = self.read_dispatch(dispatch_id)
        if packet.get("status") != "invoked" or not packet.get("invocationId"):
            raise StoreError.single("status", "dispatch-state", "completion requires a recorded invocation")
        task = self.store.read_task(packet["taskId"])
        if task.get("status") != "IN_PROGRESS":
            raise StoreError.single("status", "task-status", "the task is not in progress")
        if len(task.get("contractVersions") or []) != packet.get("contractVersion"):
            raise StoreError.single("contractVersion", "contract-version", "contract version does not match the task")
        return packet

    def _contract(self, task_id: str) -> dict[str, Any]:
        directory = self.store.root / "plans"
        if not directory.is_dir():
            raise StoreError.single("contract", "schema-required", "task contract is missing")
        for path in sorted(directory.glob("*.json")):
            plan = read_record(path)
            if plan.get("projectId") != self.store.project_id or plan.get("persistence") != "complete":
                continue
            for contract in plan.get("contracts") or []:
                if contract.get("taskId") == task_id:
                    for name in ("objective", "scope", "exclusions", "input", "expectedOutput", "acceptance", "verificationMethod"):
                        require_text(contract.get(name), name)
                    if not contract.get("allowedPaths"):
                        raise StoreError.single("allowedPaths", "allowed-paths", "owned files are required")
                    return contract
        raise StoreError.single("contract", "schema-required", "task contract is missing")

    def _dependency_evidence(self, depends_on: list[str]) -> list[dict[str, str]]:
        evidence: list[dict[str, str]] = []
        for dependency_id in depends_on:
            predecessor = self.store.read_task(dependency_id)
            evidence.append({"taskId": dependency_id, "status": str(predecessor.get("status"))})
        return evidence

    def _reject_open_dispatch(self, task_id: str) -> None:
        for packet in self.list_dispatches(task_id):
            if packet.get("status") in _OPEN:
                raise StoreError.single("dispatchId", "dispatch-conflict", "an open dispatch already exists for this task")

    def _reject_reused_invocation(self, invocation_id: str) -> None:
        for packet in self.list_dispatches():
            if packet.get("invocationId") == invocation_id:
                raise StoreError.single("invocationId", "dispatch-evidence", "invocation id is already recorded")
        directory = self.store.root / "dispatch"
        if not directory.is_dir():
            return
        for path in directory.glob("*.jsonl"):
            for line in _read_lines(path):
                if line.get("invocationId") == invocation_id:
                    raise StoreError.single("invocationId", "dispatch-evidence", "invocation id is already recorded")

    def _packet_path(self, dispatch_id: str) -> Path:
        return self.store.root / "dispatch" / "packets" / f"{dispatch_id}.json"


def _with_history(packet: dict[str, Any], status: str, actor: str, at: str) -> dict[str, Any]:
    updated = json.loads(json.dumps(packet))
    updated["status"] = status
    updated["history"] = [*updated.get("history", []), {"status": status, "at": at, "actor": actor}]
    return updated


def _append_line(store: ControlStore, line: dict[str, Any]) -> None:
    path = store.root / "dispatch" / f"{line['taskId']}.jsonl"
    existing = path.read_text(encoding="utf-8") if path.exists() else ""
    from store.persistence import atomic_write_text

    atomic_write_text(path, existing + json.dumps(line, ensure_ascii=False) + "\n")


def _lines(store: ControlStore, task_id: str) -> list[dict[str, Any]]:
    path = store.root / "dispatch" / f"{task_id}.jsonl"
    if not path.exists():
        return []
    return _read_lines(path)


def _read_lines(path: Path) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            found.append(json.loads(line))
    return found


def _check_proposed(store: ControlStore, proposed: dict[str, Any]):
    return _staged(store, proposed_task=proposed, line=None)


def _check_with_line(store: ControlStore, line: dict[str, Any]):
    return _staged(store, proposed_task=None, line=line)


def _staged(store: ControlStore, *, proposed_task: dict[str, Any] | None, line: dict[str, Any] | None):
    staging = Path(tempfile.mkdtemp(prefix="dispatch-stage-"))
    try:
        policy = store.root / "policy.json"
        if policy.is_file():
            shutil.copy2(policy, staging / "policy.json")
        for name in ("tasks", "dispatch", "qa"):
            source = store.root / name
            if source.is_dir():
                shutil.copytree(source, staging / name, ignore=shutil.ignore_patterns("packets"))
        if proposed_task is not None:
            tasks = staging / "tasks"
            tasks.mkdir(exist_ok=True)
            (tasks / f"{proposed_task['taskId']}.json").write_text(
                json.dumps(proposed_task, indent=2) + "\n",
                encoding="utf-8",
            )
        if line is not None:
            dispatch = staging / "dispatch"
            dispatch.mkdir(exist_ok=True)
            path = dispatch / f"{line['taskId']}.jsonl"
            existing = path.read_text(encoding="utf-8") if path.exists() else ""
            path.write_text(existing + json.dumps(line) + "\n", encoding="utf-8")
        return check_control_tree(staging, store.project_id)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
