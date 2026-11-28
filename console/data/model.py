"""Read organization, project, task, dispatch, and agent records.

Markdown is returned only as labeled context. Task status and dispatch status
come from JSON control records. This module does not write.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from console.data.guard import (
    GuardError,
    contains_secret,
    inside,
    is_excluded_dir,
    is_sensitive_file,
    safe_project_id,
)

TASK_STATUSES = (
    "PENDING",
    "IN_PROGRESS",
    "BLOCKED",
    "IMPLEMENTED",
    "VERIFIED",
    "ACCEPTED",
)
TEXT_LIMIT = 240_000
JSON_LIMIT = 1_000_000
WORK_HEADING = re.compile(r"^## (\d{4}-\d{2}-\d{2}) — (.+)$")
PHASE_LINE = re.compile(r"^- Current lifecycle phase:\s*(.+?)\s*$", re.MULTILINE)
UPDATED_LINE = re.compile(r"^- Last updated:\s*(.+?)\s*$", re.MULTILINE)
H1 = re.compile(r"^# (.+)$", re.MULTILINE)
SORTABLE_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}")


class ProjectNotFound(GuardError):
    def __init__(self) -> None:
        super().__init__("project-not-found", "project was not found")


def empty_task_counts() -> dict[str, int]:
    return {status: 0 for status in TASK_STATUSES}


def _relative(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except (OSError, ValueError):
        return "repository-file"


def _read_text(root: Path, path: Path, limit: int) -> tuple[str | None, str | None]:
    if is_sensitive_file(path):
        return None, "sensitive file skipped"
    try:
        checked = inside(root, path)
    except GuardError as error:
        return None, error.message
    if not checked.is_file():
        return None, None
    try:
        size = checked.stat().st_size
    except OSError:
        return None, "file could not be read"
    if size > limit:
        return None, "file exceeds read limit"
    try:
        text = checked.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None, "file could not be read"
    if contains_secret(text):
        return None, "secret pattern rejected"
    return text, None


def _read_json(root: Path, path: Path) -> tuple[Any, str | None]:
    text, problem = _read_text(root, path, JSON_LIMIT)
    if problem or text is None:
        return None, problem
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None, "invalid JSON"
    if contains_secret(value):
        return None, "secret pattern rejected"
    return value, None


def _clip(value: object, limit: int = 400) -> str | None:
    if not isinstance(value, str):
        return None
    if contains_secret(value):
        return None
    text = " ".join(value.split())
    if len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def _sanitize(value: object, depth: int = 0) -> object:
    if contains_secret(value):
        return {"omitted": True, "reason": "secret pattern rejected"}
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        return _clip(value, 500)
    if depth >= 3:
        return {"omitted": True, "reason": "nested value not expanded"}
    if isinstance(value, list):
        return [_sanitize(item, depth + 1) for item in value[:20]]
    if isinstance(value, dict):
        kept: dict[str, object] = {}
        for key, item in list(value.items())[:30]:
            name = str(key)
            if name.lower() in {"password", "secret", "token", "authorization", "api_key", "apikey"}:
                continue
            kept[name[:80]] = _sanitize(item, depth + 1)
        return kept
    return None


def _first_paragraph(text: str) -> str | None:
    """First prose paragraph. Headings, lists, and tables are not a description."""
    paragraph: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            if paragraph:
                break
            continue
        if stripped.startswith(("-", "*", "|", ">")) or stripped[:2].rstrip(".").isdigit() or (
            stripped[0].isdigit() and ". " in stripped[:4]
        ):
            if paragraph:
                break
            continue
        paragraph.append(stripped)
    return _clip(" ".join(paragraph), 360)


def _heading(text: str) -> str | None:
    match = H1.search(text)
    return _clip(match.group(1), 160) if match else None


def _frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end < 0:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[3:end].splitlines():
        if ":" not in line:
            continue
        key, raw = line.split(":", 1)
        meta[key.strip()] = raw.strip().strip("\"'")
    return meta, text[end + 4 :]


def _project_dirs(root: Path) -> list[Path]:
    projects = root / "projects"
    if not projects.is_dir() or projects.is_symlink():
        return []
    found: list[Path] = []
    try:
        children = sorted(projects.iterdir(), key=lambda item: item.name.lower())
    except OSError:
        return []
    for child in children:
        if not child.is_dir() or child.is_symlink() or is_excluded_dir(child.name):
            continue
        try:
            inside(root, child)
        except GuardError:
            continue
        if not _is_project(root, child):
            continue
        found.append(child)
    return found


def _is_project(root: Path, path: Path) -> bool:
    del root
    for name in ("PROJECT_STATE.md", "CLIENT_BRIEF.md"):
        marker = path / name
        if marker.is_file() and not marker.is_symlink() and not is_sensitive_file(marker):
            return True
    policy = path / "control" / "policy.json"
    return policy.is_file() and not policy.is_symlink() and not is_sensitive_file(policy)


def _state_fields(root: Path, project: Path) -> dict[str, str | None]:
    text, problem = _read_text(root, project / "PROJECT_STATE.md", TEXT_LIMIT)
    if text is None:
        return {"phase": None, "lastUpdated": None, "excerpt": None, "problem": problem}
    phase = PHASE_LINE.search(text)
    updated = UPDATED_LINE.search(text)
    excerpt = None
    marker = "## Verified summary"
    if marker in text:
        after = text.split(marker, 1)[1]
        excerpt = _first_paragraph(after)
    return {
        "phase": _clip(phase.group(1), 180) if phase else None,
        "lastUpdated": _clip(updated.group(1), 180) if updated else None,
        "excerpt": excerpt,
        "problem": None,
    }


def _description(root: Path, project: Path) -> tuple[str | None, str | None]:
    text, _problem = _read_text(root, project / "README.md", TEXT_LIMIT)
    if text is None:
        return None, None
    return _first_paragraph(text), "README.md"


def _display_name(root: Path, project: Path) -> str:
    text, _problem = _read_text(root, project / "README.md", TEXT_LIMIT)
    heading = _heading(text) if text else None
    return heading or project.name


def _blocker(task: dict[str, Any]) -> str | None:
    if task.get("status") != "BLOCKED":
        return None
    attempts = task.get("attempts")
    if isinstance(attempts, list):
        for attempt in reversed(attempts):
            if isinstance(attempt, dict):
                cause = _clip(attempt.get("cause"), 300)
                if cause:
                    return cause
    transitions = task.get("transitions")
    if isinstance(transitions, list):
        for transition in reversed(transitions):
            if isinstance(transition, dict) and transition.get("to") == "BLOCKED":
                return _clip(transition.get("reason"), 300)
    return None


def _task_view(root: Path, path: Path, record: dict[str, Any]) -> dict[str, Any]:
    versions = record.get("contractVersions")
    depends = record.get("dependsOn")
    status = record.get("status")
    return {
        "projectId": record.get("projectId") if isinstance(record.get("projectId"), str) else None,
        "taskId": record.get("taskId") if isinstance(record.get("taskId"), str) else path.stem,
        "objective": _clip(record.get("objective"), 400),
        "title": None,
        "titleSource": "no title field on the task record; objective is shown separately",
        "owner": record.get("owner") if isinstance(record.get("owner"), str) else None,
        "status": status if isinstance(status, str) else None,
        "dependsOn": [item for item in depends if isinstance(item, str)] if isinstance(depends, list) else [],
        "contractVersion": len(versions) if isinstance(versions, list) and versions else None,
        "blocker": _blocker(record),
        "attemptCount": len(record.get("attempts")) if isinstance(record.get("attempts"), list) else 0,
        "maxAttempts": record.get("maxAttempts") if isinstance(record.get("maxAttempts"), int) else None,
        "source": _relative(root, path),
    }


def read_tasks(root: Path, project_id: str) -> dict[str, Any]:
    project = _require_project(root, project_id)
    directory = project / "control" / "tasks"
    tasks: list[dict[str, Any]] = []
    warnings: list[str] = []
    if not directory.is_dir():
        return {"projectId": project_id, "tasks": [], "counts": empty_task_counts(), "warnings": ["control/tasks is absent"]}
    try:
        paths = sorted(path for path in directory.iterdir() if path.is_file() and path.suffix == ".json" and not path.is_symlink())
    except OSError:
        return {"projectId": project_id, "tasks": [], "counts": empty_task_counts(), "warnings": ["control/tasks could not be listed"]}
    counts = empty_task_counts()
    for path in paths:
        if is_sensitive_file(path):
            warnings.append(f"{path.name} skipped")
            continue
        record, problem = _read_json(root, path)
        if problem or not isinstance(record, dict):
            warnings.append(f"{path.name}: {problem or 'record is not an object'}")
            continue
        view = _task_view(root, path, record)
        tasks.append(view)
        if view["status"] in counts:
            counts[view["status"]] += 1
    return {"projectId": project_id, "tasks": tasks, "counts": counts, "warnings": warnings}


def _packet_view(root: Path, path: Path, record: dict[str, Any]) -> dict[str, Any]:
    return {
        "dispatchId": record.get("dispatchId") if isinstance(record.get("dispatchId"), str) else path.stem,
        "taskId": record.get("taskId") if isinstance(record.get("taskId"), str) else None,
        "agentRole": record.get("agentRole") if isinstance(record.get("agentRole"), str) else None,
        "invocationId": record.get("invocationId") if isinstance(record.get("invocationId"), str) else None,
        "dispatchStatus": record.get("status") if isinstance(record.get("status"), str) else None,
        "contractVersion": record.get("contractVersion") if isinstance(record.get("contractVersion"), int) else None,
        "result": _sanitize(record.get("result")),
        "evidence": _sanitize(record.get("evidence")),
        "cursorEnforcesOwnership": False,
        "source": _relative(root, path),
    }


def _line_view(record: dict[str, Any]) -> dict[str, Any]:
    invoked = record.get("invoked")
    return {
        "taskId": record.get("taskId") if isinstance(record.get("taskId"), str) else None,
        "at": _clip(record.get("at"), 80),
        "actor": _clip(record.get("actor"), 80),
        "outcome": _clip(record.get("outcome"), 80),
        "invoked": invoked if isinstance(invoked, bool) else None,
        "invocationId": record.get("invocationId") if isinstance(record.get("invocationId"), str) else None,
    }


def read_dispatches(root: Path, project_id: str) -> dict[str, Any]:
    project = _require_project(root, project_id)
    warnings: list[str] = []
    packets: list[dict[str, Any]] = []
    lines: list[dict[str, Any]] = []
    packet_dir = project / "control" / "dispatch" / "packets"
    line_dir = project / "control" / "dispatch"
    if packet_dir.is_dir() and not packet_dir.is_symlink():
        for path in sorted(packet_dir.glob("*.json")):
            if path.is_symlink() or is_sensitive_file(path):
                continue
            record, problem = _read_json(root, path)
            if problem or not isinstance(record, dict):
                warnings.append(f"{path.name}: {problem or 'record is not an object'}")
                continue
            packets.append(_packet_view(root, path, record))
    if line_dir.is_dir() and not line_dir.is_symlink():
        for path in sorted(line_dir.glob("*.jsonl")):
            if path.is_symlink() or is_sensitive_file(path):
                continue
            text, problem = _read_text(root, path, JSON_LIMIT)
            if problem or text is None:
                warnings.append(f"{path.name}: {problem or 'file could not be read'}")
                continue
            for index, raw in enumerate(text.splitlines(), start=1):
                if not raw.strip():
                    continue
                try:
                    record = json.loads(raw)
                except json.JSONDecodeError:
                    warnings.append(f"{path.name}:{index} invalid JSON")
                    continue
                if contains_secret(record) or not isinstance(record, dict):
                    warnings.append(f"{path.name}:{index} skipped")
                    continue
                lines.append(_line_view(record))
    by_invocation = {}
    for packet in packets:
        invocation_id = packet.get("invocationId")
        if invocation_id:
            by_invocation.setdefault(invocation_id, []).append(packet["dispatchId"])
    unmatched: list[dict[str, Any]] = []
    for line in lines:
        linked = by_invocation.get(line.get("invocationId") or "")
        if linked:
            line["linkedDispatchIds"] = linked
        else:
            line["linkedDispatchIds"] = []
            unmatched.append(line)
    counts: dict[str, int] = {}
    for packet in packets:
        status = packet.get("dispatchStatus") or "unrecorded"
        counts[status] = counts.get(status, 0) + 1
    return {
        "projectId": project_id,
        "dispatches": packets,
        "invocationLines": lines,
        "unlinkedInvocationLines": unmatched,
        "counts": counts,
        "warnings": warnings,
        "note": "A prepared packet is not an invocation. An invocation id is not task completion or QA verification.",
    }


def _risks(root: Path, project: Path) -> dict[str, Any]:
    text, problem = _read_text(root, project / "RISKS_AND_ISSUES.md", TEXT_LIMIT)
    if text is None:
        return {"risks": [], "parse": "absent" if problem is None else "unparsed", "warnings": [problem] if problem else []}
    rows = [line for line in text.splitlines() if line.startswith("|")]
    if len(rows) < 2:
        return {"risks": [], "parse": "unparsed", "warnings": ["risk table was not found"]}
    headers = [cell.strip() for cell in rows[0].strip("|").split("|")]
    risks: list[dict[str, str]] = []
    for row in rows[2:]:
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if len(cells) != len(headers) or not cells[0] or set(cells[0]) <= {"-", " "}:
            continue
        item = {headers[index][:40]: _clip(cells[index], 240) or "" for index in range(len(headers))}
        risks.append(item)
    if not risks:
        return {"risks": [], "parse": "unparsed", "warnings": ["risk table was not found"]}
    return {"risks": risks[:40], "parse": "parsed", "warnings": []}


def _work_log_events(root: Path, project: Path) -> list[dict[str, Any]]:
    text, _problem = _read_text(root, project / "WORK_LOG.md", TEXT_LIMIT)
    if text is None:
        return []
    events: list[dict[str, Any]] = []
    for sequence, line in enumerate(text.splitlines()):
        match = WORK_HEADING.match(line.strip())
        if not match:
            continue
        events.append(
            {
                "source": "work-log",
                "projectId": project.name,
                "at": match.group(1),
                "atPrecision": "date",
                "sequence": sequence,
                "title": _clip(match.group(2), 180),
                "detail": None,
            }
        )
    return events


def _transition_events(root: Path, project_id: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    project = _require_project(root, project_id)
    directory = project / "control" / "tasks"
    if not directory.is_dir():
        return events
    for path in sorted(directory.glob("*.json")):
        record, problem = _read_json(root, path)
        if problem or not isinstance(record, dict):
            continue
        transitions = record.get("transitions")
        if not isinstance(transitions, list):
            continue
        task_id = record.get("taskId") if isinstance(record.get("taskId"), str) else path.stem
        for sequence, transition in enumerate(transitions):
            if not isinstance(transition, dict):
                continue
            recorded_at = transition.get("at") if isinstance(transition.get("at"), str) else None
            events.append(
                {
                    "source": "task-transition",
                    "projectId": project_id,
                    "taskId": task_id,
                    "at": _clip(recorded_at, 80) if recorded_at else None,
                    "atPrecision": "recorded" if recorded_at and SORTABLE_TIME.match(recorded_at) else "missing",
                    "sequence": sequence,
                    "title": _clip(f"{transition.get('from')} → {transition.get('to')}", 180),
                    "detail": _clip(transition.get("reason"), 240),
                }
            )
    return events


def read_activity(root: Path, project_id: str | None = None) -> dict[str, Any]:
    projects = [_require_project(root, project_id)] if project_id else _project_dirs(root)
    dated: list[dict[str, Any]] = []
    undated: list[dict[str, Any]] = []
    for project in projects:
        for event in _work_log_events(root, project):
            dated.append(event)
        try:
            transitions = _transition_events(root, project.name)
        except ProjectNotFound:
            transitions = []
        for event in transitions:
            if event.get("at") and event.get("atPrecision") != "missing":
                dated.append(event)
            else:
                undated.append(event)
    dated.sort(key=lambda item: (str(item.get("at")), int(item.get("sequence") or 0)), reverse=True)
    return {
        "events": dated[:40],
        "undated": undated[:20],
        "truncated": len(dated) > 40,
        "note": "Dates come from work-log headings or recorded transition timestamps. No clock time is added.",
    }


def _require_project(root: Path, project_id: str) -> Path:
    safe_project_id(project_id)
    for project in _project_dirs(root):
        if project.name == project_id:
            return project
    raise ProjectNotFound()


def _summary(root: Path, project: Path) -> dict[str, Any]:
    state = _state_fields(root, project)
    description, source = _description(root, project)
    tasks = read_tasks(root, project.name)
    dispatches = read_dispatches(root, project.name)
    return {
        "id": project.name,
        "name": _display_name(root, project),
        "description": description,
        "descriptionSource": source,
        "phase": state["phase"],
        "lastUpdated": state["lastUpdated"],
        "stateExcerpt": state["excerpt"],
        "taskCounts": tasks["counts"],
        "taskCount": len(tasks["tasks"]),
        "dispatchCounts": dispatches["counts"],
        "dispatchCount": len(dispatches["dispatches"]),
    }


def list_projects(root: Path) -> dict[str, Any]:
    projects = [_summary(root, project) for project in _project_dirs(root)]
    return {
        "projects": projects,
        "discovery": "Directories under projects/ with PROJECT_STATE.md, CLIENT_BRIEF.md, or control/policy.json. Template directories are excluded.",
    }


def read_project(root: Path, project_id: str) -> dict[str, Any]:
    project = _require_project(root, project_id)
    state = _state_fields(root, project)
    requirements_text, requirements_problem = _read_text(root, project / "REQUIREMENTS.md", TEXT_LIMIT)
    tasks = read_tasks(root, project_id)
    dispatches = read_dispatches(root, project_id)
    risks = _risks(root, project)
    activity = read_activity(root, project_id)
    return {
        "project": _summary(root, project),
        "state": {
            "phase": state["phase"],
            "lastUpdated": state["lastUpdated"],
            "excerpt": state["excerpt"],
            "source": "PROJECT_STATE.md" if (project / "PROJECT_STATE.md").is_file() else None,
            "available": state["phase"] is not None or state["excerpt"] is not None,
        },
        "requirements": {
            "present": requirements_text is not None,
            "heading": _heading(requirements_text) if requirements_text else None,
            "source": "REQUIREMENTS.md" if requirements_text else None,
            "problem": requirements_problem,
        },
        "markdownTaskRegisterPresent": (project / "TASKS.md").is_file(),
        "tasks": tasks,
        "dispatches": dispatches,
        "risks": risks,
        "activity": activity,
        "note": "TASKS.md is a markdown register. Execution status is the JSON task list.",
    }


def list_agents(root: Path) -> dict[str, Any]:
    directory = root / ".cursor" / "agents"
    agents: list[dict[str, Any]] = []
    if directory.is_dir() and not directory.is_symlink():
        for path in sorted(directory.glob("*.md")):
            if path.is_symlink() or is_sensitive_file(path):
                continue
            text, problem = _read_text(root, path, TEXT_LIMIT)
            if text is None:
                agents.append(
                    {
                        "id": path.stem,
                        "name": path.stem,
                        "description": None,
                        "role": None,
                        "configurationStatus": "Configured",
                        "runtimeStatus": "Unknown",
                        "problem": problem,
                    }
                )
                continue
            meta, body = _frontmatter(text)
            agents.append(
                {
                    "id": path.stem,
                    "name": _clip(meta.get("name"), 80) or path.stem,
                    "description": _clip(meta.get("description"), 300),
                    "role": _heading(body),
                    "configurationStatus": "Configured",
                    "runtimeStatus": "Unknown",
                    "runtimeEvidence": None,
                }
            )
    return {
        "agents": agents,
        "configuredCount": len(agents),
        "runningCount": None,
        "note": "Configured means a definition file exists. Runtime status stays Unknown without a live process record.",
    }


def read_organization(root: Path) -> dict[str, Any]:
    readme, readme_problem = _read_text(root, root / "README.md", TEXT_LIMIT)
    projects = list_projects(root)
    agents = list_agents(root)
    task_counts = empty_task_counts()
    dispatch_counts: dict[str, int] = {}
    task_total = 0
    dispatch_total = 0
    for project in projects["projects"]:
        task_total += int(project["taskCount"])
        dispatch_total += int(project["dispatchCount"])
        for status, count in project["taskCounts"].items():
            task_counts[status] = task_counts.get(status, 0) + count
        for status, count in project["dispatchCounts"].items():
            dispatch_counts[status] = dispatch_counts.get(status, 0) + count
    activity = read_activity(root)
    return {
        "name": _heading(readme) if readme else None,
        "description": _first_paragraph(readme) if readme else None,
        "descriptionSource": "README.md" if readme else None,
        "readmeProblem": readme_problem,
        "readOnly": True,
        "projectCount": len(projects["projects"]),
        "configuredAgentCount": agents["configuredCount"],
        "runningAgentCount": None,
        "runningAgentStatus": "Unknown",
        "taskCounts": task_counts,
        "taskTotal": task_total,
        "dispatchCounts": dispatch_counts,
        "dispatchTotal": dispatch_total,
        "projects": projects["projects"],
        "recentActivity": activity["events"][:8],
        "activityNote": activity["note"],
    }


def health() -> dict[str, Any]:
    return {"ok": True, "bind": "127.0.0.1", "readOnly": True}
