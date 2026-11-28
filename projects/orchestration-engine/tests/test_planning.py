"""Intake, analysis, and planning tests. They do not start tasks."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from planning.service import PartialPersistence, PlanningService
from store.control import ControlStore
from store.errors import StoreError

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "orchestration-engine"
AT = "2026-11-28T16:30:00+07:00"


def _service(directory: Path) -> PlanningService:
    root = directory / "control"
    root.mkdir()
    shutil.copy(ROOT / "control" / "policy.json", root / "policy.json")
    return PlanningService(ControlStore(root, PROJECT))


def _request(service: PlanningService, request_id: str = "request-1") -> dict:
    return service.receive_request(
        request_id=request_id,
        original_request="Client original text",
        normalized_request="Normalized request text",
        source="main-orchestrator",
        received_at=AT,
        actor="main-agent",
        metadata={"channel": "session"},
    )


def _analysis(service: PlanningService, request_id: str = "request-1", analysis_id: str = "analysis-1", **overrides) -> dict:
    payload = {
        "request_id": request_id,
        "analysis_id": analysis_id,
        "actor": "main-agent",
        "at": AT,
        "objective": "Store the request",
        "scope": "control records",
        "deliverables": ["a plan"],
        "constraints": ["local only"],
        "business_requirements": ["keep the original text"],
        "technical_constraints": ["standard library"],
        "acceptance_criteria": ["the plan can be read back"],
        "assumptions": [
            {"id": "assume-1", "statement": "One project", "owner": "main-agent", "consequence": "no cross-project copy"}
        ],
        "risks": ["partial write"],
        "dependencies": [],
        "open_questions": [
            {"question": "Which file layout?", "classification": "no-client-decision", "reason": "technical choice"}
        ],
        "approval_requirements": [],
    }
    payload.update(overrides)
    return service.record_analysis(**payload)


def _task(task_id: str = "task-b", depends_on: list[str] | None = None, reasons: dict[str, str] | None = None) -> dict:
    return {
        "taskId": task_id,
        "title": f"Title {task_id}",
        "description": f"Describe {task_id}",
        "taskType": "local-record",
        "objective": f"Objective {task_id}",
        "scope": "control records",
        "exclusions": "none",
        "input": "the analysis",
        "expectedOutput": f"Output {task_id}",
        "dependsOn": [] if depends_on is None else depends_on,
        "dependencyReasons": {} if reasons is None else reasons,
        "allowedPaths": [f"projects/orchestration-engine/{task_id}/"],
        "acceptance": f"Acceptance {task_id}",
        "verificationMethod": "run checker",
        "constraints": "local only",
        "risk": "low",
        "owner": "main-agent",
        "actionClass": "local",
    }


class IntakeTests(unittest.TestCase):
    def test_receive_preserves_original_and_rereads(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            saved = _request(service)
            self.assertEqual(saved["projectId"], PROJECT)
            again = service.read_request("request-1")
            self.assertEqual(again["originalRequest"], "Client original text")
            self.assertEqual(again["normalizedRequest"], "Normalized request text")
            self.assertNotEqual(again["originalRequest"], again["normalizedRequest"])
            with self.assertRaises(StoreError):
                service.receive_request(
                    request_id="request-1",
                    original_request="Other",
                    normalized_request="Other normalized",
                    source="main-orchestrator",
                    received_at=AT,
                    actor="main-agent",
                )

    def test_missing_required_request_field(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            with self.assertRaises(StoreError):
                service.receive_request(
                    original_request="",
                    normalized_request="Normalized",
                    source="main-orchestrator",
                    received_at=AT,
                    actor="main-agent",
                )
            self.assertFalse((service.store.root / "intakes").exists())


class AnalysisTests(unittest.TestCase):
    def test_analysis_keeps_original_and_classifies_questions(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            _request(service)
            saved = _analysis(
                service,
                open_questions=[
                    {"question": "Which file layout?", "classification": "no-client-decision", "reason": ""},
                    {"question": "Is the public API documented?", "classification": "research", "reason": ""},
                    {
                        "question": "May we assume one project?",
                        "classification": "assumption",
                        "reason": "",
                        "assumptionId": "assume-1",
                    },
                    {"question": "May the budget change?", "classification": "blocking", "reason": "ADR-0009 leaves the budget at 0"},
                ],
            )
            self.assertFalse(saved["clientConfirmed"])
            self.assertEqual(saved["sourceRequest"]["originalRequest"], "Client original text")
            self.assertEqual(service.read_request("request-1")["originalRequest"], "Client original text")
            self.assertEqual(
                [item["classification"] for item in saved["openQuestions"]],
                ["no-client-decision", "research", "assumption", "blocking"],
            )

    def test_blocking_question_needs_a_reason_and_missing_request_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            with self.assertRaises(StoreError):
                _analysis(service, request_id="missing-request")
            _request(service)
            with self.assertRaises(StoreError) as caught:
                _analysis(
                    service,
                    analysis_id="analysis-blocked",
                    open_questions=[{"question": "Change the budget?", "classification": "blocking", "reason": ""}],
                )
            self.assertIn("blocking-question", caught.exception.rules())

    def test_wrong_project_intake_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            path = service.store.root / "intakes"
            path.mkdir()
            (path / "request-foreign.json").write_text(
                '{"recordType":"intake","projectId":"other-project","requestId":"request-foreign","originalRequest":"x","normalizedRequest":"y"}',
                encoding="utf-8",
            )
            with self.assertRaises(StoreError) as caught:
                _analysis(service, request_id="request-foreign", analysis_id="analysis-foreign")
            self.assertIn("project-id", caught.exception.rules())


class PlanTests(unittest.TestCase):
    def test_valid_plan_creates_pending_tasks_through_the_store(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            _request(service)
            _analysis(service)
            plan = service.create_plan(
                analysis_id="analysis-1",
                plan_id="plan-1",
                actor="main-agent",
                at=AT,
                tasks=[
                    _task("task-a"),
                    _task("task-b", ["task-a"], {"task-a": "task-b reads the record task-a stores"}),
                ],
            )
            self.assertEqual(plan["persistence"], "complete")
            self.assertFalse(plan["executed"])
            self.assertEqual(plan["taskIds"], ["task-a", "task-b"])
            self.assertEqual(plan["contracts"][1]["contractVersion"], 1)
            self.assertEqual(plan["contracts"][1]["planId"], "plan-1")
            self.assertEqual(plan["contracts"][1]["requestId"], "request-1")
            stored = service.store.read_task("task-b")
            self.assertEqual(stored["status"], "PENDING")
            self.assertEqual(stored["attempts"], [])
            self.assertEqual(stored["intakeId"], "request-1")
            self.assertEqual(len(stored["contractVersions"]), 1)
            self.assertEqual(service.assess_plan("plan-1")["complete"], True)

    def test_cycle_self_dependency_and_missing_dependency_write_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            _request(service)
            _analysis(service)
            cases = [
                [_task("task-a", ["task-b"], {"task-b": "needs b"}), _task("task-b", ["task-a"], {"task-a": "needs a"})],
                [_task("task-a", ["task-a"], {"task-a": "itself"})],
                [_task("task-a", ["missing-task"], {"missing-task": "ghost"})],
            ]
            rules = []
            for tasks in cases:
                with self.assertRaises(StoreError) as caught:
                    service.create_plan(analysis_id="analysis-1", plan_id="plan-1", actor="main-agent", at=AT, tasks=tasks)
                rules.append(next(iter(caught.exception.rules())))
            self.assertEqual(rules, ["dependency-cycle", "dependency-self", "dependency-missing"])
            self.assertFalse((service.store.root / "plans").exists())
            self.assertFalse((service.store.root / "tasks").exists())

    def test_incomplete_contract_and_denied_action_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            _request(service)
            _analysis(service)
            missing_output = _task("task-a")
            missing_output["expectedOutput"] = ""
            missing_acceptance = _task("task-a")
            missing_acceptance["acceptance"] = ""
            paid = _task("task-a")
            paid["actionClass"] = "spend"
            for task in (missing_output, missing_acceptance, paid):
                with self.assertRaises(StoreError):
                    service.create_plan(analysis_id="analysis-1", plan_id="plan-1", actor="main-agent", at=AT, tasks=[task])
            self.assertFalse((service.store.root / "tasks").exists())

    def test_blocking_question_prevents_the_plan(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            _request(service)
            _analysis(
                service,
                open_questions=[{"question": "Raise the budget?", "classification": "blocking", "reason": "the budget is 0"}],
            )
            with self.assertRaises(StoreError) as caught:
                service.create_plan(analysis_id="analysis-1", plan_id="plan-1", actor="main-agent", at=AT, tasks=[_task("task-a")])
            self.assertIn("blocking-question", caught.exception.rules())
            self.assertFalse((service.store.root / "plans").exists())

    def test_partial_persistence_is_not_reported_as_success(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            _request(service)
            _analysis(service)
            original = service.store.create_task

            def fail_second(**kwargs):
                if kwargs["task_id"] == "task-b":
                    raise StoreError.single("taskId", "io", "record could not be written")
                return original(**kwargs)

            service.store.create_task = fail_second
            with self.assertRaises(PartialPersistence) as caught:
                service.create_plan(
                    analysis_id="analysis-1",
                    plan_id="plan-1",
                    actor="main-agent",
                    at=AT,
                    tasks=[_task("task-a"), _task("task-b")],
                )
            self.assertEqual(caught.exception.stored_task_ids, ["task-a"])
            self.assertEqual(caught.exception.failed_task_id, "task-b")
            self.assertIn("partial-plan", caught.exception.rules())
            assessment = service.assess_plan("plan-1")
            self.assertFalse(assessment["complete"])
            self.assertEqual(assessment["persistence"], "incomplete")
            self.assertEqual(service.store.read_task("task-a")["status"], "PENDING")

    def test_foreign_analysis_project_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            service = _service(Path(temporary))
            _request(service)
            saved = _analysis(service)
            saved["projectId"] = "other-project"
            path = service.store.root / "analyses" / "analysis-1.json"
            path.write_text(__import__("json").dumps(saved), encoding="utf-8")
            with self.assertRaises(StoreError) as caught:
                service.create_plan(analysis_id="analysis-1", plan_id="plan-1", actor="main-agent", at=AT, tasks=[_task("task-a")])
            self.assertIn("project-id", caught.exception.rules())
            self.assertFalse((service.store.root / "tasks").exists())


if __name__ == "__main__":
    unittest.main()
