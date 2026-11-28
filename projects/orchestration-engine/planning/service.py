"""Intake, analysis, and planning. The orchestrator supplies the meaning. This module stores and checks it."""

from __future__ import annotations

import hashlib
from typing import Any

from checker.constants import ALLOWED_ACTION_CLASSES, ALLOWED_OWNERS, DENIED_ACTION_CLASSES
from planning.graph import topological_order
from planning.records import read_record, require_id, require_text, write_record
from store.control import ControlStore
from store.errors import StoreError, TaskNotFound

_QUESTION_CLASSES = ("no-client-decision", "research", "assumption", "blocking")
_DENIED_ADR = {"external": "ADR-0008", "spend": "ADR-0009", "production": "ADR-0010"}


class PartialPersistence(StoreError):
    def __init__(self, plan_id: str, stored_task_ids: list[str], failed_task_id: str) -> None:
        super().__init__(
            StoreError.single(
                "persistence",
                "partial-plan",
                "plan persistence is incomplete",
            ).report
        )
        self.plan_id = plan_id
        self.stored_task_ids = list(stored_task_ids)
        self.failed_task_id = failed_task_id


class PlanningService:
    def __init__(self, store: ControlStore) -> None:
        self.store = store

    def receive_request(
        self,
        *,
        original_request: str,
        normalized_request: str,
        source: str,
        received_at: str,
        actor: str,
        request_id: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        original = require_text(original_request, "originalRequest")
        normalized = require_text(normalized_request, "normalizedRequest")
        require_text(source, "source")
        require_text(received_at, "receivedAt")
        require_text(actor, "actor")
        if metadata is None:
            metadata = {}
        if not isinstance(metadata, dict):
            raise StoreError.single("metadata", "schema-type", "metadata must be an object")
        chosen = request_id or _stable_id("intake", self.store.project_id, original, received_at)
        require_id(chosen, "requestId")
        path = self.store.root / "intakes" / f"{chosen}.json"
        if path.exists():
            raise StoreError.single("requestId", "request-id", "requestId already exists")
        record = {
            "recordType": "intake",
            "projectId": self.store.project_id,
            "requestId": chosen,
            "receivedAt": received_at,
            "source": source,
            "actor": actor,
            "originalRequest": original,
            "normalizedRequest": normalized,
            "metadata": metadata,
        }
        return write_record(path, record)

    def read_request(self, request_id: str) -> dict[str, Any]:
        require_id(request_id, "requestId")
        return read_record(self.store.root / "intakes" / f"{request_id}.json")

    def record_analysis(
        self,
        *,
        request_id: str,
        analysis_id: str,
        actor: str,
        at: str,
        objective: str,
        scope: str,
        deliverables: list[str],
        constraints: list[str],
        business_requirements: list[str],
        technical_constraints: list[str],
        acceptance_criteria: list[str],
        assumptions: list[dict[str, str]],
        risks: list[str],
        dependencies: list[str],
        open_questions: list[dict[str, str]],
        approval_requirements: list[str],
        separate_capabilities: bool = False,
        single_capability_exception: str | None = None,
    ) -> dict[str, Any]:
        require_id(request_id, "requestId")
        require_id(analysis_id, "analysisId")
        intake = self.read_request(request_id)
        if intake.get("projectId") != self.store.project_id:
            raise StoreError.single("projectId", "project-id", "projectId does not match the active project")
        require_text(actor, "actor")
        require_text(at, "at")
        require_text(objective, "objective")
        require_text(scope, "scope")
        lists = {
            "deliverables": deliverables,
            "constraints": constraints,
            "businessRequirements": business_requirements,
            "technicalConstraints": technical_constraints,
            "acceptanceCriteria": acceptance_criteria,
            "risks": risks,
            "dependencies": dependencies,
            "approvalRequirements": approval_requirements,
        }
        for name, value in lists.items():
            _string_list(value, name)
        checked_assumptions = _assumptions(assumptions)
        checked_questions = _questions(open_questions, {item["id"] for item in checked_assumptions})
        path = self.store.root / "analyses" / f"{analysis_id}.json"
        if path.exists():
            raise StoreError.single("analysisId", "analysis-id", "analysisId already exists")
        record = {
            "recordType": "analysis",
            "projectId": self.store.project_id,
            "analysisId": analysis_id,
            "requestId": request_id,
            "actor": actor,
            "at": at,
            "objective": objective,
            "scope": scope,
            **lists,
            "assumptions": checked_assumptions,
            "openQuestions": checked_questions,
            "separateCapabilities": separate_capabilities,
            "singleCapabilityException": single_capability_exception or "",
            "clientConfirmed": False,
            "sourceRequest": {
                "requestId": request_id,
                "originalRequest": intake["originalRequest"],
                "normalizedRequest": intake["normalizedRequest"],
            },
        }
        return write_record(path, record)

    def read_analysis(self, analysis_id: str) -> dict[str, Any]:
        require_id(analysis_id, "analysisId")
        return read_record(self.store.root / "analyses" / f"{analysis_id}.json")

    def create_plan(
        self,
        *,
        analysis_id: str,
        plan_id: str,
        actor: str,
        at: str,
        tasks: list[dict[str, Any]],
    ) -> dict[str, Any]:
        require_id(analysis_id, "analysisId")
        require_id(plan_id, "planId")
        require_text(actor, "actor")
        require_text(at, "at")
        analysis = self.read_analysis(analysis_id)
        if analysis.get("projectId") != self.store.project_id:
            raise StoreError.single("projectId", "project-id", "projectId does not match the active project")
        if any(item.get("classification") == "blocking" for item in analysis.get("openQuestions", [])):
            raise StoreError.single("openQuestions", "blocking-question", "a blocking question prevents planning")
        if not isinstance(tasks, list) or not tasks:
            raise StoreError.single("tasks", "schema-required", "a plan needs at least one task")
        if analysis.get("separateCapabilities") and not str(analysis.get("singleCapabilityException") or "").strip() and len(tasks) < 2:
            raise StoreError.single("tasks", "capability-split", "separate capabilities need more than one task")
        prepared = [_prepare_task(task) for task in tasks]
        existing = {item["taskId"]: list(item.get("dependsOn") or []) for item in self.store.list_tasks()}
        for task in prepared:
            if task["taskId"] in existing:
                raise StoreError.single("taskId", "task-id", "taskId already exists")
        order = topological_order(prepared, existing)
        by_id = {task["taskId"]: task for task in prepared}
        path = self.store.root / "plans" / f"{plan_id}.json"
        if path.exists():
            raise StoreError.single("planId", "plan-id", "planId already exists")
        contracts = [
            _contract(by_id[task_id], index, plan_id, analysis["requestId"], self.store.project_id, actor, at)
            for index, task_id in enumerate(order, start=1)
        ]
        incomplete = _plan_record(plan_id, analysis, actor, at, order, contracts, "incomplete")
        write_record(path, incomplete)
        stored: list[str] = []
        try:
            for task_id in order:
                task = by_id[task_id]
                self.store.create_task(
                    task_id=task_id,
                    intake_id=analysis["requestId"],
                    objective=task["objective"],
                    scope=task["scope"],
                    exclusions=task["exclusions"],
                    owner=task["owner"],
                    depends_on=task["dependsOn"],
                    allowed_paths=task["allowedPaths"],
                    acceptance=task["acceptance"],
                    verification_method=task["verificationMethod"],
                    actor=actor,
                    at=at,
                    required_predecessor_status=task["requiredPredecessorStatus"],
                    predecessor_override_reason=task.get("predecessorOverrideReason"),
                )
                stored.append(task_id)
        except StoreError as error:
            failed = order[len(stored)] if len(stored) < len(order) else ""
            raise PartialPersistence(plan_id, stored, failed) from error
        complete = _plan_record(plan_id, analysis, actor, at, order, contracts, "complete")
        try:
            saved = write_record(path, complete)
        except StoreError as error:
            raise PartialPersistence(plan_id, stored, "") from error
        return saved

    def read_plan(self, plan_id: str) -> dict[str, Any]:
        require_id(plan_id, "planId")
        return read_record(self.store.root / "plans" / f"{plan_id}.json")

    def assess_plan(self, plan_id: str) -> dict[str, Any]:
        plan = self.read_plan(plan_id)
        missing: list[str] = []
        for task_id in plan.get("taskIds", []):
            try:
                task = self.store.read_task(task_id)
            except TaskNotFound:
                missing.append(str(task_id))
                continue
            if task.get("projectId") != self.store.project_id or task.get("intakeId") != plan.get("requestId"):
                missing.append(str(task_id))
        complete = plan.get("persistence") == "complete" and not missing
        return {
            "planId": plan_id,
            "complete": complete,
            "persistence": plan.get("persistence"),
            "missingTaskIds": missing,
        }


def _string_list(value: object, field_name: str) -> None:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise StoreError.single(field_name, "schema-type", "field must be an array of strings")


def _assumptions(value: object) -> list[dict[str, str]]:
    if not isinstance(value, list):
        raise StoreError.single("assumptions", "schema-type", "assumptions must be an array")
    checked: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, dict):
            raise StoreError.single("assumptions", "schema-type", "assumption must be an object")
        assumption_id = require_id(item.get("id"), "assumptions.id")
        if assumption_id in seen:
            raise StoreError.single("assumptions.id", "assumption-id", "assumption id is duplicated")
        seen.add(assumption_id)
        checked.append(
            {
                "id": assumption_id,
                "statement": require_text(item.get("statement"), "assumptions.statement"),
                "owner": require_text(item.get("owner"), "assumptions.owner"),
                "consequence": require_text(item.get("consequence"), "assumptions.consequence"),
            }
        )
    return checked


def _questions(value: object, assumption_ids: set[str]) -> list[dict[str, str]]:
    if not isinstance(value, list):
        raise StoreError.single("openQuestions", "schema-type", "openQuestions must be an array")
    checked: list[dict[str, str]] = []
    for item in value:
        if not isinstance(item, dict):
            raise StoreError.single("openQuestions", "schema-type", "open question must be an object")
        classification = item.get("classification")
        if classification not in _QUESTION_CLASSES:
            raise StoreError.single("classification", "question-class", "question classification is not allowed")
        question = require_text(item.get("question"), "openQuestions.question")
        reason = item.get("reason") if isinstance(item.get("reason"), str) else ""
        assumption_id = item.get("assumptionId") if isinstance(item.get("assumptionId"), str) else ""
        if classification == "blocking" and not reason.strip():
            raise StoreError.single("reason", "blocking-question", "a blocking question needs a reason")
        if classification == "assumption" and assumption_id not in assumption_ids:
            raise StoreError.single("assumptionId", "assumption-link", "an assumption question must name an assumption")
        checked.append(
            {
                "question": question,
                "classification": classification,
                "reason": reason,
                "assumptionId": assumption_id,
            }
        )
    return checked


def _prepare_task(task: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(task, dict):
        raise StoreError.single("tasks", "schema-type", "task must be an object")
    action_class = task.get("actionClass") or "local"
    if action_class not in ALLOWED_ACTION_CLASSES:
        raise StoreError.single("actionClass", "schema-type", "actionClass is not an allowed class")
    if action_class in DENIED_ACTION_CLASSES:
        raise StoreError.single(
            "actionClass",
            "denied-action",
            f"paid, external, or production work is refused ({_DENIED_ADR[str(action_class)]})",
        )
    owner = require_text(task.get("owner"), "owner")
    if owner not in ALLOWED_OWNERS:
        raise StoreError.single("owner", "owner", "owner is not the main agent or an allow-listed role")
    depends_on = task.get("dependsOn")
    allowed_paths = task.get("allowedPaths")
    if not isinstance(depends_on, list) or not all(isinstance(item, str) and item.strip() for item in depends_on):
        raise StoreError.single("dependsOn", "schema-type", "dependsOn must be an array of task ids")
    if not isinstance(allowed_paths, list) or not allowed_paths or not all(isinstance(item, str) and item.strip() for item in allowed_paths):
        raise StoreError.single("allowedPaths", "allowed-paths", "owned files are required")
    prepared = {
        "taskId": require_id(task.get("taskId"), "taskId"),
        "title": require_text(task.get("title"), "title"),
        "description": require_text(task.get("description"), "description"),
        "taskType": require_text(task.get("taskType"), "taskType"),
        "objective": require_text(task.get("objective"), "objective"),
        "scope": require_text(task.get("scope"), "scope"),
        "exclusions": require_text(task.get("exclusions"), "exclusions"),
        "input": require_text(task.get("input"), "input"),
        "expectedOutput": require_text(task.get("expectedOutput"), "expectedOutput"),
        "dependsOn": list(depends_on),
        "dependencyReasons": dict(task.get("dependencyReasons") or {}),
        "allowedPaths": list(allowed_paths),
        "acceptance": require_text(task.get("acceptance"), "acceptance"),
        "verificationMethod": require_text(task.get("verificationMethod"), "verificationMethod"),
        "constraints": require_text(task.get("constraints"), "constraints"),
        "risk": require_text(task.get("risk"), "risk"),
        "owner": owner,
        "approvalRequirement": task.get("approvalRequirement") if isinstance(task.get("approvalRequirement"), str) else "",
        "actionClass": action_class,
        "requiredPredecessorStatus": task.get("requiredPredecessorStatus") or "VERIFIED",
    }
    if prepared["requiredPredecessorStatus"] not in ("VERIFIED", "IMPLEMENTED"):
        raise StoreError.single("requiredPredecessorStatus", "predecessor-status", "required predecessor status is not allowed")
    if prepared["requiredPredecessorStatus"] == "IMPLEMENTED":
        prepared["predecessorOverrideReason"] = require_text(task.get("predecessorOverrideReason"), "predecessorOverrideReason")
    return prepared


def _contract(
    task: dict[str, Any],
    order: int,
    plan_id: str,
    request_id: str,
    project_id: str,
    actor: str,
    at: str,
) -> dict[str, Any]:
    return {
        "contractVersion": 1,
        "order": order,
        "taskId": task["taskId"],
        "projectId": project_id,
        "requestId": request_id,
        "planId": plan_id,
        "title": task["title"],
        "description": task["description"],
        "taskType": task["taskType"],
        "objective": task["objective"],
        "scope": task["scope"],
        "exclusions": task["exclusions"],
        "input": task["input"],
        "expectedOutput": task["expectedOutput"],
        "dependsOn": task["dependsOn"],
        "dependencyReasons": task["dependencyReasons"],
        "allowedPaths": task["allowedPaths"],
        "acceptance": task["acceptance"],
        "verificationMethod": task["verificationMethod"],
        "constraints": task["constraints"],
        "risk": task["risk"],
        "owner": task["owner"],
        "approvalRequirement": task["approvalRequirement"],
        "actionClass": task["actionClass"],
        "createdAt": at,
        "createdBy": actor,
    }


def _plan_record(
    plan_id: str,
    analysis: dict[str, Any],
    actor: str,
    at: str,
    order: list[str],
    contracts: list[dict[str, Any]],
    persistence: str,
) -> dict[str, Any]:
    return {
        "recordType": "plan",
        "projectId": analysis["projectId"],
        "planId": plan_id,
        "requestId": analysis["requestId"],
        "analysisId": analysis["analysisId"],
        "actor": actor,
        "at": at,
        "objective": analysis["objective"],
        "deliverables": analysis["deliverables"],
        "taskIds": order,
        "contracts": contracts,
        "persistence": persistence,
        "clientConfirmed": False,
        "executed": False,
    }


def _stable_id(prefix: str, *parts: str) -> str:
    digest = hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]
    return f"{prefix}-{digest}"
