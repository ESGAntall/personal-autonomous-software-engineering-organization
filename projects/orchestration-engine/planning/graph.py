"""Plan-time dependency graph checks. Predecessor status stays in the checker."""

from __future__ import annotations

from typing import Any

from store.errors import StoreError


def topological_order(tasks: list[dict[str, Any]], existing: dict[str, list[str]]) -> list[str]:
    new_ids = [task["taskId"] for task in tasks]
    if len(new_ids) != len(set(new_ids)):
        raise StoreError.single("taskId", "task-id", "taskId is duplicated")
    known = set(existing) | set(new_ids)
    edges: dict[str, list[str]] = {task_id: list(deps) for task_id, deps in existing.items()}
    for task in tasks:
        task_id = task["taskId"]
        depends_on = task["dependsOn"]
        reasons = task.get("dependencyReasons")
        if not isinstance(reasons, dict):
            reasons = {}
        for dependency_id in depends_on:
            if dependency_id == task_id:
                raise StoreError.single("dependsOn", "dependency-self", "a task cannot depend on itself")
            if dependency_id not in known:
                raise StoreError.single("dependsOn", "dependency-missing", "dependency id does not exist")
            reason = reasons.get(dependency_id)
            if not isinstance(reason, str) or not reason.strip():
                raise StoreError.single("dependencyReasons", "dependency-reason", "each dependency needs a reason")
        edges[task_id] = list(depends_on)
    _reject_cycles(edges)
    return _order_new_tasks(new_ids, edges)


def _reject_cycles(edges: dict[str, list[str]]) -> None:
    visiting: set[str] = set()
    visited: set[str] = set()

    def walk(task_id: str) -> None:
        if task_id in visited:
            return
        if task_id in visiting:
            raise StoreError.single("dependsOn", "dependency-cycle", "dependency cycle detected")
        visiting.add(task_id)
        for dependency_id in edges.get(task_id, []):
            if dependency_id in edges:
                walk(dependency_id)
        visiting.remove(task_id)
        visited.add(task_id)

    for task_id in list(edges):
        walk(task_id)


def _order_new_tasks(new_ids: list[str], edges: dict[str, list[str]]) -> list[str]:
    pending = set(new_ids)
    ordered: list[str] = []
    while pending:
        ready = [
            task_id
            for task_id in new_ids
            if task_id in pending and all(dependency_id not in pending for dependency_id in edges[task_id])
        ]
        if not ready:
            raise StoreError.single("dependsOn", "dependency-cycle", "dependency cycle detected")
        ordered.extend(ready)
        pending.difference_update(ready)
    return ordered
