"""Dispatch tracking tests. Invocation ids here are fixtures, not Cursor ids."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from dispatcher.ownership import classify_changes, inspect_worktree
from dispatcher.service import Dispatcher
from planning.service import PlanningService
from store.control import ControlStore
from store.errors import StoreError

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "orchestration-engine"
AT = "2026-11-28T17:00:00+07:00"


def _service(directory: Path) -> tuple[PlanningService, Dispatcher]:
    root = directory / "control"
    root.mkdir()
    shutil.copy(ROOT / "control" / "policy.json", root / "policy.json")
    store = ControlStore(root, PROJECT)
    return PlanningService(store), Dispatcher(store)


def _ready(planner: PlanningService, task_id: str = "task-a") -> None:
    planner.receive_request(
        request_id="request-1",
        original_request="Client original text",
        normalized_request="Normalized request text",
        source="main-orchestrator",
        received_at=AT,
        actor="main-agent",
    )
    planner.record_analysis(
        request_id="request-1",
        analysis_id="analysis-1",
        actor="main-agent",
        at=AT,
        objective="Prepare a local record",
        scope="control records",
        deliverables=["a record"],
        constraints=["local only"],
        business_requirements=["keep the original"],
        technical_constraints=["standard library"],
        acceptance_criteria=["the record exists"],
        assumptions=[],
        risks=["none"],
        dependencies=[],
        open_questions=[],
        approval_requirements=[],
    )
    planner.create_plan(
        analysis_id="analysis-1",
        plan_id="plan-1",
        actor="main-agent",
        at=AT,
        tasks=[
            {
                "taskId": task_id,
                "title": "Local record",
                "description": "Write only inside the owned prefix",
                "taskType": "local-record",
                "objective": "Prepare a local record",
                "scope": "control records",
                "exclusions": "none",
                "input": "the analysis",
                "expectedOutput": "a stored record",
                "dependsOn": [],
                "dependencyReasons": {},
                "allowedPaths": [f"projects/orchestration-engine/{task_id}/"],
                "acceptance": "the record exists",
                "verificationMethod": "run checker",
                "constraints": "local only",
                "risk": "low",
                "owner": "main-agent",
                "actionClass": "local",
            }
        ],
    )


class PrepareTests(unittest.TestCase):
    def test_prepare_keeps_the_task_pending(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            planner, dispatcher = _service(Path(temporary))
            _ready(planner)
            packet = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            task = dispatcher.store.read_task("task-a")
            self.assertEqual(packet["status"], "prepared")
            self.assertIsNone(packet["invocationId"])
            self.assertFalse(packet["cursorEnforcesOwnership"])
            self.assertEqual(packet["contractVersion"], 1)
            self.assertEqual(task["status"], "PENDING")
            self.assertEqual(task["attempts"], [])
            self.assertFalse((dispatcher.store.root / "dispatch" / "task-a.jsonl").exists())

    def test_prepare_rejects_ineligible_tasks(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            planner, dispatcher = _service(Path(temporary))
            with self.assertRaises(StoreError):
                dispatcher.prepare_dispatch("missing-task", "engineering-architect", "main-agent", AT)
            _ready(planner)
            started = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            dispatcher.record_invocation(started["dispatchId"], "fixture-invocation-1", "main-agent", AT)
            with self.assertRaises(StoreError):
                dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            self.assertEqual(dispatcher.store.read_task("task-a")["status"], "IN_PROGRESS")


class InvocationTests(unittest.TestCase):
    def test_invocation_starts_the_task_and_rejects_bad_ids(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            planner, dispatcher = _service(Path(temporary))
            _ready(planner)
            packet = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            before = dispatcher.store.read_task("task-a")["status"]
            self.assertEqual(before, "PENDING")
            with self.assertRaises(StoreError):
                dispatcher.record_invocation(packet["dispatchId"], "", "main-agent", AT)
            self.assertEqual(dispatcher.store.read_task("task-a")["status"], "PENDING")
            saved = dispatcher.record_invocation(packet["dispatchId"], "fixture-invocation-1", "main-agent", AT)
            self.assertEqual(saved["status"], "invoked")
            self.assertEqual(dispatcher.store.read_task("task-a")["status"], "IN_PROGRESS")
            self.assertTrue(dispatcher.assess_dispatch(packet["dispatchId"])["consistent"])
            with self.assertRaises(StoreError):
                dispatcher.record_invocation(packet["dispatchId"], "fixture-invocation-2", "main-agent", AT)

    def test_failed_line_write_is_not_success(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            planner, dispatcher = _service(Path(temporary))
            _ready(planner)
            packet = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)

            def fail_line(store, line):
                raise StoreError.single("$", "io", "record could not be written")

            import dispatcher.service as service_module

            original = service_module._append_line
            service_module._append_line = fail_line
            try:
                with self.assertRaises(StoreError) as caught:
                    dispatcher.record_invocation(packet["dispatchId"], "fixture-invocation-1", "main-agent", AT)
                self.assertIn("dispatch-inconsistent", caught.exception.rules())
            finally:
                service_module._append_line = original
            self.assertEqual(dispatcher.store.read_task("task-a")["status"], "PENDING")
            self.assertEqual(dispatcher.read_dispatch(packet["dispatchId"])["status"], "invocation-pending")
            self.assertFalse(dispatcher.assess_dispatch(packet["dispatchId"])["consistent"])


class CompletionTests(unittest.TestCase):
    def test_success_and_failure_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            planner, dispatcher = _service(Path(temporary))
            _ready(planner)
            packet = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            with self.assertRaises(StoreError):
                dispatcher.record_completion(
                    packet["dispatchId"],
                    {"taskId": "task-a", "contractVersion": 1, "outcome": "success"},
                    "evidence",
                    "main-agent",
                    AT,
                )
            dispatcher.record_invocation(packet["dispatchId"], "fixture-invocation-1", "main-agent", AT)
            with self.assertRaises(StoreError) as caught:
                dispatcher.record_completion(
                    packet["dispatchId"],
                    {"taskId": "task-a", "contractVersion": 1, "outcome": "VERIFIED"},
                    "evidence",
                    "main-agent",
                    AT,
                )
            self.assertIn("status-guard", caught.exception.rules())
            failed = dispatcher.record_failure(packet["dispatchId"], "local check failed", "the checker failed", "main-agent", AT)
            self.assertEqual(failed["status"], "failed")
            task = dispatcher.store.read_task("task-a")
            self.assertEqual(task["status"], "BLOCKED")
            self.assertEqual(task["attempts"][0]["outcome"], "failed")
            self.assertEqual(len(task["attempts"]), 1)
            with self.assertRaises(StoreError):
                dispatcher.record_completion(
                    packet["dispatchId"],
                    {"taskId": "task-a", "contractVersion": 1, "outcome": "success"},
                    "again",
                    "main-agent",
                    AT,
                )

    def test_success_reaches_implemented_only(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            planner, dispatcher = _service(Path(temporary))
            _ready(planner)
            packet = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            dispatcher.record_invocation(packet["dispatchId"], "fixture-invocation-1", "main-agent", AT)
            with self.assertRaises(StoreError):
                dispatcher.record_completion(
                    packet["dispatchId"],
                    {"taskId": "task-b", "contractVersion": 1, "outcome": "success"},
                    "evidence",
                    "main-agent",
                    AT,
                )
            saved = dispatcher.record_completion(
                packet["dispatchId"],
                {"taskId": "task-a", "contractVersion": 1, "outcome": "success"},
                "the owned file was written",
                "main-agent",
                AT,
                changed_paths=["projects/orchestration-engine/task-a/record.txt"],
            )
            self.assertEqual(saved["status"], "completed")
            self.assertEqual(dispatcher.store.read_task("task-a")["status"], "IMPLEMENTED")
            self.assertNotEqual(dispatcher.store.read_task("task-a")["status"], "VERIFIED")
            with self.assertRaises(StoreError):
                dispatcher.record_completion(
                    packet["dispatchId"],
                    {"taskId": "task-a", "contractVersion": 1, "outcome": "success"},
                    "again",
                    "main-agent",
                    AT,
                )


class GuardTests(unittest.TestCase):
    def test_dependency_denied_action_and_reused_invocation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            planner, dispatcher = _service(Path(temporary))
            _ready(planner, "task-a")
            planner.create_plan(
                analysis_id="analysis-1",
                plan_id="plan-2",
                actor="main-agent",
                at=AT,
                tasks=[
                    {
                        "taskId": "task-b",
                        "title": "Follow on",
                        "description": "Wait for task-a",
                        "taskType": "local-record",
                        "objective": "Follow task-a",
                        "scope": "control records",
                        "exclusions": "none",
                        "input": "task-a",
                        "expectedOutput": "a follow-up record",
                        "dependsOn": ["task-a"],
                        "dependencyReasons": {"task-a": "task-b reads the record task-a stores"},
                        "allowedPaths": ["projects/orchestration-engine/task-b/"],
                        "acceptance": "the follow-up exists",
                        "verificationMethod": "run checker",
                        "constraints": "local only",
                        "risk": "low",
                        "owner": "main-agent",
                        "actionClass": "local",
                    }
                ],
            )
            with self.assertRaises(StoreError) as caught:
                dispatcher.prepare_dispatch("task-b", "engineering-architect", "main-agent", AT)
            self.assertIn("dependency-blocked", caught.exception.rules())
            self.assertEqual(dispatcher.store.read_task("task-b")["status"], "PENDING")
            plan_path = dispatcher.store.root / "plans" / "plan-1.json"
            plan = json.loads(plan_path.read_text(encoding="utf-8"))
            plan["contracts"][0]["actionClass"] = "spend"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaises(StoreError) as caught:
                dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            self.assertIn("denied-action", caught.exception.rules())
            plan["contracts"][0]["actionClass"] = "local"
            plan["contracts"][0]["expectedOutput"] = ""
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            with self.assertRaises(StoreError):
                dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            plan["contracts"][0]["expectedOutput"] = "a stored record"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            first = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            dispatcher.record_invocation(first["dispatchId"], "fixture-invocation-1", "main-agent", AT)
            second_root = dispatcher.store
            task = second_root.read_task("task-a")
            extra = json.loads(json.dumps(task["contractVersions"][0]))
            task["contractVersions"].append(extra)
            second_root.commit_task(task)
            packet_b = None
            planner.receive_request(
                request_id="request-2",
                original_request="Second original",
                normalized_request="Second normalized",
                source="main-orchestrator",
                received_at=AT,
                actor="main-agent",
            )
            planner.record_analysis(
                request_id="request-2",
                analysis_id="analysis-2",
                actor="main-agent",
                at=AT,
                objective="Another record",
                scope="control records",
                deliverables=["another"],
                constraints=["local only"],
                business_requirements=["none"],
                technical_constraints=["standard library"],
                acceptance_criteria=["stored"],
                assumptions=[],
                risks=["none"],
                dependencies=[],
                open_questions=[],
                approval_requirements=[],
            )
            planner.create_plan(
                analysis_id="analysis-2",
                plan_id="plan-3",
                actor="main-agent",
                at=AT,
                tasks=[
                    {
                        "taskId": "task-c",
                        "title": "Third",
                        "description": "Independent",
                        "taskType": "local-record",
                        "objective": "Another record",
                        "scope": "control records",
                        "exclusions": "none",
                        "input": "the analysis",
                        "expectedOutput": "another record",
                        "dependsOn": [],
                        "dependencyReasons": {},
                        "allowedPaths": ["projects/orchestration-engine/task-c/"],
                        "acceptance": "stored",
                        "verificationMethod": "run checker",
                        "constraints": "local only",
                        "risk": "low",
                        "owner": "main-agent",
                        "actionClass": "local",
                    }
                ],
            )
            packet_b = dispatcher.prepare_dispatch("task-c", "engineering-architect", "main-agent", AT)
            with self.assertRaises(StoreError) as caught:
                dispatcher.record_invocation(packet_b["dispatchId"], "fixture-invocation-1", "main-agent", AT)
            self.assertIn("dispatch-evidence", caught.exception.rules())
            current = dispatcher.store.read_task("task-c")
            current["contractVersions"].append(json.loads(json.dumps(current["contractVersions"][0])))
            dispatcher.store.commit_task(current)
            with self.assertRaises(StoreError) as caught:
                dispatcher.record_invocation(packet_b["dispatchId"], "fixture-invocation-2", "main-agent", AT)
            self.assertIn("contract-version", caught.exception.rules())
            self.assertEqual(dispatcher.store.read_task("task-c")["status"], "PENDING")


class OwnershipTests(unittest.TestCase):
    def test_inside_and_outside_paths_are_classified(self) -> None:
        report = classify_changes(
            ["projects/orchestration-engine/task-a/"],
            [
                "projects/orchestration-engine/task-a/record.txt",
                "projects/orchestration-engine/other/file.txt",
            ],
        )
        self.assertEqual(report["inside"], ["projects/orchestration-engine/task-a/record.txt"])
        self.assertEqual(report["outside"], ["projects/orchestration-engine/other/file.txt"])
        self.assertFalse(report["enforcedByCursor"])

    def test_outside_change_blocks_completion_and_is_not_deleted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            outside = root / "outside.txt"
            outside.write_text("keep me", encoding="utf-8")
            planner, dispatcher = _service(root)
            _ready(planner)
            packet = dispatcher.prepare_dispatch("task-a", "engineering-architect", "main-agent", AT)
            dispatcher.record_invocation(packet["dispatchId"], "fixture-invocation-1", "main-agent", AT)
            with self.assertRaises(StoreError):
                dispatcher.record_completion(
                    packet["dispatchId"],
                    {"taskId": "task-a", "contractVersion": 1, "outcome": "success"},
                    "evidence",
                    "main-agent",
                    AT,
                    changed_paths=["projects/orchestration-engine/other/file.txt"],
                )
            self.assertEqual(outside.read_text(encoding="utf-8"), "keep me")
            self.assertEqual(dispatcher.store.read_task("task-a")["status"], "IN_PROGRESS")

    def test_git_status_reports_paths_without_deleting_them(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            repo = Path(temporary)
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
            owned = repo / "projects" / "orchestration-engine" / "task-a"
            owned.mkdir(parents=True)
            (owned / "inside.txt").write_text("inside", encoding="utf-8")
            (repo / "outside.txt").write_text("outside", encoding="utf-8")
            report = inspect_worktree(repo, ["projects/orchestration-engine/task-a/"])
            self.assertIn("projects/orchestration-engine/task-a/inside.txt", report["inside"])
            self.assertIn("outside.txt", report["outside"])
            self.assertFalse(report["enforcedByCursor"])
            self.assertEqual((repo / "outside.txt").read_text(encoding="utf-8"), "outside")


if __name__ == "__main__":
    unittest.main()
