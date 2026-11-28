"""Append one allowed transition. Dependency truth stays in the checker."""

from __future__ import annotations

import json
from typing import Any

from checker.constants import ALLOWED_ACTION_CLASSES, DENIED_ACTION_CLASSES
from store.control import ControlStore
from store.edges import ALLOWED_EDGES
from store.errors import StoreError


class TransitionEngine:
    def __init__(self, store: ControlStore) -> None:
        self.store = store

    def transition(
        self,
        task_id: str,
        *,
        to: str,
        actor: str,
        reason: str,
        outcome: str,
        at: str,
        action_class: str | None = None,
        cause: str | None = None,
        review_id: str | None = None,
    ) -> dict[str, Any]:
        if to in ("VERIFIED", "ACCEPTED"):
            raise StoreError.single("status", "status-guard", "this API cannot set VERIFIED or ACCEPTED")
        for name, value in (("actor", actor), ("reason", reason), ("outcome", outcome), ("at", at)):
            if not isinstance(value, str) or not value.strip():
                raise StoreError.single(name, "schema-required", "required field is missing")
        proposed = self.preview(
            task_id,
            to=to,
            actor=actor,
            reason=reason,
            outcome=outcome,
            at=at,
            action_class=action_class,
            cause=cause,
            review_id=review_id,
        )
        return self.store.commit_task(proposed)

    def preview(
        self,
        task_id: str,
        *,
        to: str,
        actor: str,
        reason: str,
        outcome: str,
        at: str,
        action_class: str | None = None,
        cause: str | None = None,
        review_id: str | None = None,
    ) -> dict[str, Any]:
        """Return the next record without writing it."""
        if to in ("VERIFIED", "ACCEPTED"):
            raise StoreError.single("status", "status-guard", "this API cannot set VERIFIED or ACCEPTED")
        for name, value in (("actor", actor), ("reason", reason), ("outcome", outcome), ("at", at)):
            if not isinstance(value, str) or not value.strip():
                raise StoreError.single(name, "schema-required", "required field is missing")
        current = self.store.read_task(task_id)
        source = current.get("status")
        if (source, to) not in ALLOWED_EDGES:
            raise StoreError.single("status", "transition", "transition is not allowed")
        proposed = json.loads(json.dumps(current))
        if to == "IN_PROGRESS":
            self._append_attempt(proposed, actor=actor, at=at, action_class=action_class)
        elif to == "BLOCKED":
            self._close_failed_attempt(proposed, cause)
        elif to == "IMPLEMENTED":
            if not isinstance(review_id, str) or not review_id.strip():
                raise StoreError.single("reviewId", "review-id", "IMPLEMENTED requires a review id")
            proposed["reviewId"] = review_id
        proposed["transitions"].append(
            {
                "from": source,
                "to": to,
                "at": at,
                "actor": actor,
                "taskId": task_id,
                "reason": reason,
                "outcome": outcome,
            }
        )
        proposed["status"] = to
        return proposed

    def _append_attempt(self, task: dict[str, Any], *, actor: str, at: str, action_class: str | None) -> None:
        if action_class not in ALLOWED_ACTION_CLASSES:
            raise StoreError.single("actionClass", "schema-type", "actionClass is not an allowed class")
        if action_class in DENIED_ACTION_CLASSES:
            raise StoreError.single("actionClass", "denied-action", "paid, external, or production attempts are refused")
        attempts = task.get("attempts")
        max_attempts = task.get("maxAttempts")
        if not isinstance(attempts, list) or not isinstance(max_attempts, int):
            raise StoreError.single("attempts", "schema-type", "attempts must be an array")
        if len(attempts) >= max_attempts:
            raise StoreError.single("attempts", "attempt-limit", "attempt count exceeds maxAttempts")
        task["attempts"] = [
            *attempts,
            {
                "index": len(attempts) + 1,
                "at": at,
                "actor": actor,
                "taskId": task["taskId"],
                "outcome": "running",
                "actionClass": action_class,
            },
        ]

    def _close_failed_attempt(self, task: dict[str, Any], cause: str | None) -> None:
        if not isinstance(cause, str) or not cause.strip():
            raise StoreError.single("cause", "schema-required", "required field is missing")
        attempts = task.get("attempts")
        if not isinstance(attempts, list) or not attempts:
            raise StoreError.single("attempts", "attempt-index", "a failure needs the open attempt")
        closed = dict(attempts[-1])
        closed["outcome"] = "failed"
        closed["cause"] = cause
        task["attempts"] = [*attempts[:-1], closed]
