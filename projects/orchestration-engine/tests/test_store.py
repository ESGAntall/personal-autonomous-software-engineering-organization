"""Control store and transition tests. They do not weaken the increment 1 checker tests."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from checker.validate import check_control_tree
from store.control import ControlStore
from store.errors import StoreError, TaskNotFound
from store.persistence import atomic_write_text
from store.transitions import TransitionEngine

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
PROJECT = "orchestration-engine"
AT = "2026-11-28T16:00:00+07:00"
FAKE_SECRET = "FAKE-NOT-A-REAL-KEY"
FAKE_HEADER = "-----BEGIN RSA PRIVATE KEY-----"


def _store(directory: Path) -> ControlStore:
    root = directory / "control"
    root.mkdir()
    shutil.copy(ROOT / "control" / "policy.json", root / "policy.json")
    return ControlStore(root, PROJECT)


def _create(store: ControlStore, task_id: str = "task-b", depends_on: list[str] | None = None) -> dict:
    return store.create_task(
        task_id=task_id,
        intake_id="intake-1",
        objective="Record a local fact",
        scope="control records",
        exclusions="none",
        owner="main-agent",
        depends_on=[] if depends_on is None else depends_on,
        allowed_paths=[f"projects/orchestration-engine/{task_id}/"],
        acceptance="The record is stored",
        verification_method="run checker",
        actor="main-agent",
        at=AT,
    )


class StoreTests(unittest.TestCase):
    def test_read_list_and_create_pending(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            created = _create(store)
            self.assertEqual(created["status"], "PENDING")
            self.assertEqual(created["transitions"][0]["reason"], "created")
            self.assertEqual(created["transitions"][0]["from"], None)
            again = store.read_task("task-b")
            self.assertEqual(again, created)
            self.assertEqual([item["taskId"] for item in store.list_tasks()], ["task-b"])
            report = check_control_tree(store.root, PROJECT)
            self.assertTrue(report.ok, report.as_dict())

    def test_missing_task(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            with self.assertRaises(TaskNotFound):
                store.read_task("missing-task")

    def test_duplicate_task_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            _create(store)
            with self.assertRaises(StoreError) as caught:
                _create(store)
            self.assertIn("task-id", caught.exception.rules())
            self.assertEqual(len(list((store.root / "tasks").glob("*.json"))), 1)

    def test_wrong_project_and_bad_schema_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            created = _create(store)
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            wrong = dict(created)
            wrong["projectId"] = "other-project"
            with self.assertRaises(StoreError) as caught:
                store.write_task(wrong, actor="main-agent")
            self.assertIn("project-id", caught.exception.rules())
            broken = dict(created)
            broken["status"] = "DONE"
            with self.assertRaises(StoreError):
                store.write_task(broken, actor="main-agent")
            extra = dict(created)
            extra["note"] = "not-in-schema"
            with self.assertRaises(StoreError) as caught:
                store.commit_task(extra)
            self.assertIn("schema-additional", caught.exception.rules())
            self.assertEqual(before, path.read_bytes())

    def test_corrupt_record_is_not_repaired(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            path = store.root / "tasks"
            path.mkdir()
            target = path / "task-b.json"
            target.write_text("{not-json", encoding="utf-8")
            with self.assertRaises(StoreError) as caught:
                store.commit_task(
                    {
                        "projectId": PROJECT,
                        "taskId": "task-b",
                        "status": "PENDING",
                    }
                )
            rendered = str(caught.exception)
            self.assertNotIn("{not-json", rendered)
            self.assertEqual("{not-json", target.read_text(encoding="utf-8"))

    def test_failed_replace_keeps_the_previous_record(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            _create(store)
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()

            def fail_replace(source, destination):
                raise OSError("replace failed")

            original = atomic_write_text.__globals__["os"].replace
            atomic_write_text.__globals__["os"].replace = fail_replace
            try:
                with self.assertRaises(StoreError) as caught:
                    store.write_task(store.read_task("task-b"), actor="main-agent")
                self.assertIn("io", caught.exception.rules())
            finally:
                atomic_write_text.__globals__["os"].replace = original
            self.assertEqual(before, path.read_bytes())
            self.assertEqual(json.loads(before), store.read_task("task-b"))


class TransitionTests(unittest.TestCase):
    def test_valid_transition_records_audit_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            _create(store)
            engine = TransitionEngine(store)
            updated = engine.transition(
                "task-b",
                to="IN_PROGRESS",
                actor="main-agent",
                reason="start",
                outcome="started",
                at=AT,
                action_class="local",
            )
            last = updated["transitions"][-1]
            self.assertEqual(
                (last["from"], last["to"], last["actor"], last["reason"], last["taskId"], last["outcome"], last["at"]),
                ("PENDING", "IN_PROGRESS", "main-agent", "start", "task-b", "started", AT),
            )
            reread = json.loads((store.root / "tasks" / "task-b.json").read_text(encoding="utf-8"))
            self.assertEqual(reread["status"], "IN_PROGRESS")
            self.assertTrue(check_control_tree(store.root, PROJECT).ok)

    def test_missing_reason_or_actor_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            _create(store)
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            engine = TransitionEngine(store)
            with self.assertRaises(StoreError):
                engine.transition("task-b", to="IN_PROGRESS", actor="main-agent", reason="", outcome="started", at=AT, action_class="local")
            with self.assertRaises(StoreError):
                engine.transition("task-b", to="IN_PROGRESS", actor="", reason="start", outcome="started", at=AT, action_class="local")
            self.assertEqual(before, path.read_bytes())

    def test_generic_api_cannot_set_verified_or_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            _create(store)
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            engine = TransitionEngine(store)
            for target in ("VERIFIED", "ACCEPTED"):
                with self.assertRaises(StoreError) as caught:
                    engine.transition(
                        "task-b",
                        to=target,
                        actor="quality-director" if target == "VERIFIED" else "client",
                        reason="skip",
                        outcome="skip",
                        at=AT,
                    )
                self.assertIn("status-guard", caught.exception.rules())
            self.assertEqual(before, path.read_bytes())

    def test_unverified_predecessor_blocks_start(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            _create(store, "task-a")
            _create(store, "task-b", depends_on=["task-a"])
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            engine = TransitionEngine(store)
            with self.assertRaises(StoreError) as caught:
                engine.transition(
                    "task-b",
                    to="IN_PROGRESS",
                    actor="main-agent",
                    reason="start",
                    outcome="started",
                    at=AT,
                    action_class="local",
                )
            self.assertIn("dependency-blocked", caught.exception.rules())
            self.assertEqual(before, path.read_bytes())

    def test_verified_predecessor_allows_start(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "control"
            shutil.copytree(FIXTURES / "valid_dependency", root)
            store = ControlStore(root, PROJECT)
            _create(store, "task-c", depends_on=["task-a"])
            engine = TransitionEngine(store)
            updated = engine.transition(
                "task-c",
                to="IN_PROGRESS",
                actor="main-agent",
                reason="start",
                outcome="started",
                at=AT,
                action_class="local",
            )
            self.assertEqual(updated["status"], "IN_PROGRESS")
            self.assertEqual(updated["dependsOn"], ["task-a"])
            self.assertTrue(check_control_tree(store.root, PROJECT).ok)

    def test_blocked_retry_and_limit(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            _create(store)
            engine = TransitionEngine(store)
            engine.transition("task-b", to="IN_PROGRESS", actor="main-agent", reason="start", outcome="started", at=AT, action_class="local")
            engine.transition("task-b", to="BLOCKED", actor="main-agent", reason="failed", outcome="blocked", at=AT, cause="local check failed")
            engine.transition("task-b", to="IN_PROGRESS", actor="main-agent", reason="retry", outcome="retried", at=AT, action_class="local")
            engine.transition("task-b", to="BLOCKED", actor="main-agent", reason="failed", outcome="blocked", at=AT, cause="local check failed")
            engine.transition("task-b", to="IN_PROGRESS", actor="main-agent", reason="retry", outcome="retried", at=AT, action_class="local")
            engine.transition("task-b", to="BLOCKED", actor="main-agent", reason="failed", outcome="blocked", at=AT, cause="local check failed")
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            with self.assertRaises(StoreError) as caught:
                engine.transition("task-b", to="IN_PROGRESS", actor="main-agent", reason="retry", outcome="retried", at=AT, action_class="local")
            self.assertIn("attempt-limit", caught.exception.rules())
            with self.assertRaises(StoreError) as caught:
                engine.transition("task-b", to="PENDING", actor="main-agent", reason="reset", outcome="reset", at=AT)
            self.assertIn("transition", caught.exception.rules())
            with self.assertRaises(StoreError) as caught:
                engine.transition("task-b", to="IN_PROGRESS", actor="main-agent", reason="retry", outcome="retried", at=AT, action_class="spend")
            self.assertIn("denied-action", caught.exception.rules())
            self.assertEqual(before, path.read_bytes())
            saved = json.loads(before)
            self.assertEqual(len(saved["attempts"]), 3)
            self.assertEqual(saved["attempts"][0]["outcome"], "failed")

    def test_secret_is_absent_from_the_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            with self.assertRaises(StoreError) as caught:
                store.create_task(
                    task_id="task-secret",
                    intake_id="intake-1",
                    objective=f"{FAKE_HEADER}\n{FAKE_SECRET}\n-----END RSA PRIVATE KEY-----",
                    scope="control records",
                    exclusions="none",
                    owner="main-agent",
                    depends_on=[],
                    allowed_paths=["projects/orchestration-engine/secret/"],
                    acceptance="The record is stored",
                    verification_method="run checker",
                    actor="main-agent",
                    at=AT,
                )
            rendered = str(caught.exception)
            self.assertNotIn(FAKE_SECRET, rendered)
            self.assertNotIn(FAKE_HEADER, rendered)
            self.assertNotIn("PRIVATE KEY", rendered)
            self.assertFalse((store.root / "tasks" / "task-secret.json").exists())

    def test_commit_cannot_skip_the_edge_or_drop_attempts(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            created = _create(store)
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            skipped = json.loads(json.dumps(created))
            skipped["status"] = "BLOCKED"
            skipped["transitions"] = [
                *created["transitions"],
                {
                    "from": "PENDING",
                    "to": "BLOCKED",
                    "at": AT,
                    "actor": "main-agent",
                    "taskId": "task-b",
                    "reason": "failed",
                    "outcome": "blocked",
                },
            ]
            with self.assertRaises(StoreError) as caught:
                store.commit_task(skipped)
            self.assertIn("transition", caught.exception.rules())
            self.assertEqual(before, path.read_bytes())
            engine = TransitionEngine(store)
            engine.transition(
                "task-b",
                to="IN_PROGRESS",
                actor="main-agent",
                reason="start",
                outcome="started",
                at=AT,
                action_class="local",
            )
            started = path.read_bytes()
            wiped = json.loads(started)
            wiped["status"] = "PENDING"
            wiped["transitions"] = created["transitions"]
            wiped["attempts"] = []
            with self.assertRaises(StoreError):
                store.commit_task(wiped)
            self.assertEqual(started, path.read_bytes())

    def test_direct_write_cannot_change_status(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            created = _create(store)
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            changed = json.loads(json.dumps(created))
            changed["status"] = "IN_PROGRESS"
            with self.assertRaises(StoreError) as caught:
                store.commit_task(changed)
            self.assertIn("transition", caught.exception.rules())
            self.assertEqual(before, path.read_bytes())

    def test_worker_cannot_change_dependencies(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            store = _store(Path(temporary))
            created = _create(store, "task-a")
            _create(store, "task-b")
            path = store.root / "tasks" / "task-b.json"
            before = path.read_bytes()
            changed = store.read_task("task-b")
            changed["dependsOn"] = ["task-a"]
            with self.assertRaises(StoreError) as caught:
                store.write_task(changed, actor="engineering-architect")
            self.assertIn("worker-authority", caught.exception.rules())
            self.assertEqual(before, path.read_bytes())
            self.assertEqual(created["status"], "PENDING")


if __name__ == "__main__":
    unittest.main()
