"""Validate a control tree. Does not write, repair, or execute tasks."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from checker.constants import (
    ALLOWED_ACTION_CLASSES,
    ALLOWED_OWNERS,
    ATTEMPT_KEYS,
    CONTRACT_KEYS,
    DENIED_ACTION_CLASSES,
    DISPATCH_KEYS,
    POLICY_MAX_ATTEMPTS,
    PREDECESSOR_STATUSES,
    QA_KEYS,
    SUCCESS_LADDER,
    TASK_KEYS,
    TASK_STATUSES,
    TRANSITION_KEYS,
    WORKER_OWNERS,
)
from checker.report import Report
from checker.secrets import scan_strings

_TASK_REQUIRED = (
    "projectId",
    "taskId",
    "intakeId",
    "objective",
    "scope",
    "exclusions",
    "owner",
    "dependsOn",
    "allowedPaths",
    "acceptance",
    "verificationMethod",
    "status",
    "transitions",
    "attempts",
    "contractVersions",
    "maxAttempts",
)


def check_control_tree(root: Path, expected_project_id: str) -> Report:
    report = Report()
    root = root.resolve()
    policy = _load_policy(root, expected_project_id, report)
    if policy is None:
        return report
    tasks = _load_tasks(root, report)
    dispatch = _load_dispatch(root, report)
    qa_records = _load_qa(root, report)
    _scan_loaded(tasks, dispatch, qa_records, report)
    _check_tasks(tasks, qa_records, expected_project_id, report)
    _check_qa(qa_records, expected_project_id, report)
    _check_dispatch(dispatch, tasks, expected_project_id, report)
    _check_path_overlap(tasks, report)
    return report


def _scan_loaded(
    tasks: dict[str, dict[str, Any]],
    dispatch: list[tuple[str, dict[str, Any]]],
    qa_records: dict[str, dict[str, Any]],
    report: Report,
) -> None:
    for path, task in tasks.items():
        scan_strings(task, path, "", report)
    for path, line in dispatch:
        scan_strings(line, path, "", report)
    for path, record in qa_records.items():
        scan_strings(record, path, "", report)


def _load_json_object(path: Path, report: Report) -> dict[str, Any] | None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        report.add(str(path), "$", "io", "record could not be read")
        return None
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        report.add(str(path), "$", "json-parse", "JSON parse failed")
        return None
    if not isinstance(value, dict):
        report.add(str(path), "$", "schema-type", "record must be a JSON object")
        return None
    return value


def _load_policy(root: Path, expected_project_id: str, report: Report) -> dict[str, Any] | None:
    path = root / "policy.json"
    policy = _load_json_object(path, report)
    if policy is None:
        return None
    scan_strings(policy, str(path), "", report)
    project_id = policy.get("projectId")
    if project_id != expected_project_id:
        report.add(str(path), "projectId", "project-id", "projectId does not match the active project")
    max_attempts = policy.get("maxAttempts")
    if max_attempts != POLICY_MAX_ATTEMPTS:
        report.add(str(path), "maxAttempts", "attempt-limit", "policy maxAttempts must be 3")
    return policy


def _load_tasks(root: Path, report: Report) -> dict[str, dict[str, Any]]:
    directory = root / "tasks"
    loaded: dict[str, dict[str, Any]] = {}
    if not directory.is_dir():
        return loaded
    for path in sorted(directory.glob("*.json")):
        value = _load_json_object(path, report)
        if value is not None:
            loaded[str(path)] = value
    return loaded


def _load_dispatch(root: Path, report: Report) -> list[tuple[str, dict[str, Any]]]:
    directory = root / "dispatch"
    loaded: list[tuple[str, dict[str, Any]]] = []
    if not directory.is_dir():
        return loaded
    for path in sorted(directory.glob("*.jsonl")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            report.add(str(path), "$", "io", "record could not be read")
            continue
        for index, line in enumerate(lines, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                report.add(str(path), f"line {index}", "json-parse", "JSON parse failed")
                continue
            if not isinstance(value, dict):
                report.add(str(path), f"line {index}", "schema-type", "dispatch line must be a JSON object")
                continue
            loaded.append((f"{path}:{index}", value))
    return loaded


def _load_qa(root: Path, report: Report) -> dict[str, dict[str, Any]]:
    directory = root / "qa"
    loaded: dict[str, dict[str, Any]] = {}
    if not directory.is_dir():
        return loaded
    for path in sorted(directory.glob("*.json")):
        value = _load_json_object(path, report)
        if value is not None:
            loaded[str(path)] = value
    return loaded


def _check_tasks(
    tasks: dict[str, dict[str, Any]],
    qa_records: dict[str, dict[str, Any]],
    expected_project_id: str,
    report: Report,
) -> None:
    by_id: dict[str, tuple[str, dict[str, Any]]] = {}
    for path, task in tasks.items():
        _reject_unknown(path, task, TASK_KEYS, report)
        _require_fields(path, task, _TASK_REQUIRED, report)
        _check_task_shape(path, task, expected_project_id, report)
        task_id = task.get("taskId")
        if isinstance(task_id, str):
            if task_id in by_id:
                report.add(path, "taskId", "task-id", "taskId is duplicated")
            else:
                by_id[task_id] = (path, task)
    for path, task in tasks.items():
        _check_dependencies(path, task, by_id, report)
        _check_attempts(path, task, report)
        _check_transitions(path, task, report)
        _check_contract_versions(path, task, report)
        _check_completion_evidence(path, task, qa_records, report)


def _reject_unknown(path: str, record: dict[str, Any], allowed: set[str], report: Report) -> None:
    for name in record:
        if name not in allowed:
            report.add(path, name, "schema-additional", "field is not in the schema")


def _require_fields(path: str, record: dict[str, Any], fields: tuple[str, ...], report: Report) -> None:
    for name in fields:
        if name not in record:
            report.add(path, name, "schema-required", "required field is missing")


def _non_empty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_task_shape(path: str, task: dict[str, Any], expected_project_id: str, report: Report) -> None:
    if task.get("projectId") != expected_project_id:
        report.add(path, "projectId", "project-id", "projectId does not match the active project")
    if task.get("status") not in TASK_STATUSES:
        report.add(path, "status", "task-status", "status is not an allowed task status")
    if task.get("owner") not in ALLOWED_OWNERS:
        report.add(path, "owner", "owner", "owner is not the main agent or an allow-listed role")
    for name in ("objective", "scope", "exclusions", "acceptance", "verificationMethod", "intakeId", "taskId"):
        if name in task and not _non_empty_string(task.get(name)):
            report.add(path, name, "schema-type", "field must be a non-empty string")
    if "dependsOn" in task and not _string_list(task.get("dependsOn")):
        report.add(path, "dependsOn", "schema-type", "dependsOn must be an array of task ids")
    if "allowedPaths" in task and not _string_list(task.get("allowedPaths")):
        report.add(path, "allowedPaths", "schema-type", "allowedPaths must be an array of path prefixes")
    if task.get("status") == "IN_PROGRESS" and isinstance(task.get("allowedPaths"), list) and not task.get("allowedPaths"):
        report.add(path, "allowedPaths", "allowed-paths", "empty allowedPaths is not assignable")
    max_attempts = task.get("maxAttempts")
    if "maxAttempts" in task and (not isinstance(max_attempts, int) or isinstance(max_attempts, bool) or not 1 <= max_attempts <= POLICY_MAX_ATTEMPTS):
        report.add(path, "maxAttempts", "attempt-limit", "maxAttempts must be an integer from 1 to 3")
    predecessor = task.get("requiredPredecessorStatus", None)
    if predecessor is not None and predecessor not in PREDECESSOR_STATUSES:
        report.add(path, "requiredPredecessorStatus", "predecessor-status", "required predecessor status is not allowed")
    if predecessor == "IMPLEMENTED" and not _non_empty_string(task.get("predecessorOverrideReason")):
        report.add(path, "predecessorOverrideReason", "predecessor-override", "IMPLEMENTED predecessor requires a reason")


def _string_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) and item.strip() for item in value)


def _meets(status: str, required: str) -> bool:
    if status not in SUCCESS_LADDER or required not in SUCCESS_LADDER:
        return False
    return SUCCESS_LADDER.index(status) >= SUCCESS_LADDER.index(required)


def _check_dependencies(
    path: str,
    task: dict[str, Any],
    by_id: dict[str, tuple[str, dict[str, Any]]],
    report: Report,
) -> None:
    depends_on = task.get("dependsOn")
    if not isinstance(depends_on, list):
        return
    missing = False
    for dependency_id in depends_on:
        if not isinstance(dependency_id, str) or dependency_id not in by_id:
            missing = True
            report.add(path, "dependsOn", "dependency-missing", "dependency id does not exist")
    status = task.get("status")
    if status == "PENDING":
        return
    if missing:
        report.add(path, "status", "dependency-blocked", "task has left PENDING with an unresolved dependency")
        return
    required = task.get("requiredPredecessorStatus", None)
    if required is None:
        report.add(path, "requiredPredecessorStatus", "dependency-blocked", "blank predecessor status blocks start")
        return
    for dependency_id in depends_on:
        if not isinstance(dependency_id, str) or dependency_id not in by_id:
            continue
        dependency_status = by_id[dependency_id][1].get("status")
        if not isinstance(dependency_status, str) or not _meets(dependency_status, required):
            report.add(path, "dependsOn", "dependency-blocked", "predecessor has not reached the required status")


def _check_attempts(path: str, task: dict[str, Any], report: Report) -> None:
    attempts = task.get("attempts")
    max_attempts = task.get("maxAttempts")
    if not isinstance(attempts, list):
        report.add(path, "attempts", "schema-type", "attempts must be an array")
        return
    if not isinstance(max_attempts, int) or isinstance(max_attempts, bool):
        return
    if len(attempts) > max_attempts:
        report.add(path, "attempts", "attempt-limit", "attempt count exceeds maxAttempts")
    latest = attempts[-1] if attempts else None
    if task.get("status") == "IN_PROGRESS" and isinstance(latest, dict) and latest.get("outcome") == "failed":
        report.add(path, "status", "failure-status", "a failed attempt leaves the task BLOCKED")
    seen: set[int] = set()
    for index, attempt in enumerate(attempts):
        field_name = f"attempts[{index}]"
        if not isinstance(attempt, dict):
            report.add(path, field_name, "schema-type", "attempt must be an object")
            continue
        _reject_unknown(path, attempt, ATTEMPT_KEYS, report)
        number = attempt.get("index")
        if number != index + 1:
            report.add(path, f"{field_name}.index", "attempt-index", "attempt indexes must be 1..n with no gaps")
        if isinstance(number, int) and number in seen:
            report.add(path, f"{field_name}.index", "attempt-index", "attempt index is duplicated")
        if isinstance(number, int):
            seen.add(number)
        action_class = attempt.get("actionClass")
        if action_class not in ALLOWED_ACTION_CLASSES:
            report.add(path, f"{field_name}.actionClass", "schema-type", "actionClass is not an allowed class")
        elif action_class in DENIED_ACTION_CLASSES:
            report.add(path, f"{field_name}.actionClass", "denied-action", "paid, external, or production attempts are refused")
        for name in ("at", "actor", "taskId", "outcome"):
            if not _non_empty_string(attempt.get(name)):
                report.add(path, f"{field_name}.{name}", "schema-required", "required field is missing")


def _check_transitions(path: str, task: dict[str, Any], report: Report) -> None:
    transitions = task.get("transitions")
    if not isinstance(transitions, list) or not transitions:
        report.add(path, "transitions", "transition", "a task requires the created transition")
        return
    status = task.get("status")
    previous: str | None = None
    for index, transition in enumerate(transitions):
        field_name = f"transitions[{index}]"
        if not isinstance(transition, dict):
            report.add(path, field_name, "schema-type", "transition must be an object")
            continue
        _reject_unknown(path, transition, TRANSITION_KEYS, report)
        for name in ("at", "actor", "reason", "taskId", "outcome"):
            if not _non_empty_string(transition.get(name)):
                report.add(path, f"{field_name}.{name}", "schema-required", "required field is missing")
        source = transition.get("from")
        target = transition.get("to")
        actor = transition.get("actor")
        if source != previous and not (index == 0 and source is None):
            report.add(path, f"{field_name}.from", "transition", "transition does not follow the previous status")
        if target not in TASK_STATUSES:
            report.add(path, f"{field_name}.to", "task-status", "status is not an allowed task status")
        if index == 0 and (source is not None or target != "PENDING" or transition.get("reason") != "created"):
            report.add(path, field_name, "transition", "the first transition must create PENDING")
        if source == "BLOCKED" and target == "PENDING":
            report.add(path, field_name, "transition", "BLOCKED does not return to PENDING")
        if source == "IN_PROGRESS" and target not in ("IMPLEMENTED", "BLOCKED"):
            report.add(path, field_name, "transition", "IN_PROGRESS ends in IMPLEMENTED or BLOCKED")
        if source == "BLOCKED" and target == "IN_PROGRESS":
            pass
        if target == "VERIFIED" and actor != "quality-director":
            report.add(path, f"{field_name}.actor", "verified-actor", "VERIFIED is not set by the authoring actor")
        if target == "ACCEPTED" and actor != "client":
            report.add(path, f"{field_name}.actor", "accepted-actor", "ACCEPTED belongs to the Client")
        if isinstance(actor, str) and actor in WORKER_OWNERS and target == "ACCEPTED":
            report.add(path, f"{field_name}.actor", "worker-authority", "a worker cannot set ACCEPTED")
        if isinstance(target, str):
            previous = target
    if previous != status:
        report.add(path, "status", "transition", "status does not match the last transition")


def _check_contract_versions(path: str, task: dict[str, Any], report: Report) -> None:
    versions = task.get("contractVersions")
    if not isinstance(versions, list) or not versions:
        report.add(path, "contractVersions", "contract-version", "at least one contract version is required")
        return
    previous_depends: Any = None
    for index, version in enumerate(versions):
        field_name = f"contractVersions[{index}]"
        if not isinstance(version, dict):
            report.add(path, field_name, "schema-type", "contract version must be an object")
            continue
        _reject_unknown(path, version, CONTRACT_KEYS, report)
        for name in ("at", "actor", "taskId", "outcome"):
            if not _non_empty_string(version.get(name)):
                report.add(path, f"{field_name}.{name}", "schema-required", "required field is missing")
        depends_on = version.get("dependsOn")
        actor = version.get("actor")
        if index > 0 and depends_on != previous_depends and actor != "main-agent":
            report.add(path, f"{field_name}.dependsOn", "worker-authority", "a worker cannot change the dependency graph")
        previous_depends = depends_on
    last = versions[-1]
    if isinstance(last, dict) and last.get("dependsOn") != task.get("dependsOn"):
        report.add(path, "contractVersions", "contract-version", "latest contract version does not match dependsOn")


def _check_completion_evidence(
    path: str,
    task: dict[str, Any],
    qa_records: dict[str, dict[str, Any]],
    report: Report,
) -> None:
    status = task.get("status")
    if status in ("IMPLEMENTED", "VERIFIED", "ACCEPTED") and not _non_empty_string(task.get("reviewId")):
        report.add(path, "reviewId", "review-id", "IMPLEMENTED and later statuses require a review id")
    if status not in ("VERIFIED", "ACCEPTED"):
        return
    task_id = task.get("taskId")
    matches = [record for record in qa_records.values() if record.get("taskId") == task_id]
    if not matches:
        report.add(path, "status", "qa-evidence", "VERIFIED requires a QA record")
        return
    record = matches[-1]
    if record.get("outcome") != "PASS":
        report.add(path, "status", "qa-evidence", "VERIFIED requires a QA PASS")
    if record.get("qaInvocationId") == record.get("authoringInvocationId"):
        report.add(path, "qaInvocationId", "qa-evidence", "QA invocation must differ from the authoring invocation")
    if not _non_empty_string(record.get("qaInvocationId")) or not _non_empty_string(record.get("authoringInvocationId")):
        report.add(path, "qaInvocationId", "qa-evidence", "QA invocation ids are required")
    if record.get("verificationMethod") != task.get("verificationMethod"):
        report.add(path, "verificationMethod", "qa-evidence", "QA method does not match the contract")


def _check_qa(qa_records: dict[str, dict[str, Any]], expected_project_id: str, report: Report) -> None:
    for path, record in qa_records.items():
        _reject_unknown(path, record, QA_KEYS, report)
        if record.get("projectId") != expected_project_id:
            report.add(path, "projectId", "project-id", "projectId does not match the active project")
        if record.get("outcome") not in ("PASS", "FAIL"):
            report.add(path, "outcome", "qa-evidence", "QA outcome must be PASS or FAIL")
        for name in ("taskId", "at", "actor", "authoringInvocationId", "qaInvocationId", "verificationMethod"):
            if not _non_empty_string(record.get(name)):
                report.add(path, name, "schema-required", "required field is missing")


def _check_dispatch(
    dispatch: list[tuple[str, dict[str, Any]]],
    tasks: dict[str, dict[str, Any]],
    expected_project_id: str,
    report: Report,
) -> None:
    known_ids = {task.get("taskId") for task in tasks.values()}
    for path, line in dispatch:
        _reject_unknown(path, line, DISPATCH_KEYS, report)
        if line.get("projectId") != expected_project_id:
            report.add(path, "projectId", "project-id", "projectId does not match the active project")
        if line.get("taskId") not in known_ids:
            report.add(path, "taskId", "dispatch-task", "dispatch taskId does not exist")
        invoked = line.get("invoked")
        invocation_id = line.get("invocationId")
        if invoked is True and not _non_empty_string(invocation_id):
            report.add(path, "invocationId", "dispatch-evidence", "invoked true requires an invocation id")
        if invoked is False and invocation_id not in (None,):
            report.add(path, "invocationId", "dispatch-evidence", "invoked false requires a null invocation id")
        if not isinstance(invoked, bool):
            report.add(path, "invoked", "schema-type", "invoked must be a boolean")
        for name in ("at", "actor", "outcome", "taskId"):
            if not _non_empty_string(line.get(name)):
                report.add(path, name, "schema-required", "required field is missing")


def _check_path_overlap(tasks: dict[str, dict[str, Any]], report: Report) -> None:
    active: list[tuple[str, list[str]]] = []
    for path, task in tasks.items():
        if task.get("status") != "IN_PROGRESS":
            continue
        prefixes = task.get("allowedPaths")
        if isinstance(prefixes, list):
            active.append((path, [item for item in prefixes if isinstance(item, str)]))
    for index, (left_path, left_paths) in enumerate(active):
        for right_path, right_paths in active[index + 1 :]:
            if _paths_overlap(left_paths, right_paths):
                report.add(left_path, "allowedPaths", "path-overlap", "IN_PROGRESS tasks share an allowed path")
                report.add(right_path, "allowedPaths", "path-overlap", "IN_PROGRESS tasks share an allowed path")


def _paths_overlap(left: list[str], right: list[str]) -> bool:
    for one in left:
        for other in right:
            if one == other or one.startswith(other.rstrip("/") + "/") or other.startswith(one.rstrip("/") + "/"):
                return True
    return False
