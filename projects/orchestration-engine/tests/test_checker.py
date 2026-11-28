"""Checker tests. Fixtures are synthetic and contain no real credentials."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from checker.validate import check_control_tree

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
PROJECT = "orchestration-engine"
FAKE_SECRET = "FAKE-NOT-A-REAL-KEY"
FAKE_HEADER = "-----BEGIN RSA PRIVATE KEY-----"


def _copy(name: str, directory: Path) -> Path:
    target = directory / name
    shutil.copytree(FIXTURES / name, target)
    return target


def _errors(root: Path) -> list[dict[str, str]]:
    return [item.as_dict() for item in check_control_tree(root, PROJECT).errors]


def _rules(root: Path) -> set[str]:
    return {item["rule"] for item in _errors(root)}


class CheckerTests(unittest.TestCase):
    def test_schema_files_match_checker_keys(self) -> None:
        from checker.constants import (
            ATTEMPT_KEYS,
            CONTRACT_KEYS,
            DISPATCH_KEYS,
            QA_KEYS,
            TASK_KEYS,
            TRANSITION_KEYS,
        )

        schema_dir = ROOT / "control" / "schema"
        task_schema = json.loads((schema_dir / "task.schema.json").read_text(encoding="utf-8"))
        dispatch_schema = json.loads((schema_dir / "dispatch-line.schema.json").read_text(encoding="utf-8"))
        qa_schema = json.loads((schema_dir / "qa.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(set(task_schema["properties"]), TASK_KEYS)
        self.assertEqual(set(task_schema["$defs"]["transition"]["properties"]), TRANSITION_KEYS)
        self.assertEqual(set(task_schema["$defs"]["attempt"]["properties"]), ATTEMPT_KEYS)
        self.assertEqual(set(task_schema["$defs"]["contractVersion"]["properties"]), CONTRACT_KEYS)
        self.assertEqual(set(dispatch_schema["properties"]), DISPATCH_KEYS)
        self.assertEqual(set(qa_schema["properties"]), QA_KEYS)
    def test_live_control_policy_is_valid(self) -> None:
        report = check_control_tree(ROOT / "control", PROJECT)
        self.assertTrue(report.ok, report.as_dict())

    def test_valid_dependency_and_dispatch(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("valid_dependency", Path(temporary))
            report = check_control_tree(root, PROJECT)
            self.assertTrue(report.ok, report.as_dict())

    def test_dependency_below_verified_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            rules = _rules(root)
            self.assertIn("dependency-blocked", rules)

    def test_missing_dependency_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-b.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["dependsOn"] = ["missing-task"]
            task["contractVersions"][0]["dependsOn"] = ["missing-task"]
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("dependency-missing", _rules(root))

    def test_blank_predecessor_status_blocks_start(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("valid_dependency", Path(temporary))
            path = root / "tasks" / "task-b.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task.pop("requiredPredecessorStatus")
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("dependency-blocked", _rules(root))

    def test_invalid_json_is_rejected_without_a_snippet(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("valid_dependency", Path(temporary))
            broken = root / "tasks" / "broken.json"
            broken.write_text("{not-json", encoding="utf-8")
            errors = _errors(root)
            self.assertTrue(any(item["rule"] == "json-parse" for item in errors))
            rendered = json.dumps(errors)
            self.assertNotIn("{not-json", rendered)

    def test_bad_status_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-a.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["status"] = "DONE"
            task["transitions"][0]["to"] = "DONE"
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("task-status", _rules(root))

    def test_wrong_project_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-a.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["projectId"] = "other-project"
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("project-id", _rules(root))

    def test_attempt_limit_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-a.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["attempts"] = [
                {
                    "index": index,
                    "at": "2026-11-28T15:01:00+07:00",
                    "actor": "main-agent",
                    "taskId": "task-a",
                    "outcome": "done",
                    "actionClass": "local",
                }
                for index in range(1, 5)
            ]
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("attempt-limit", _rules(root))

    def test_paid_attempt_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-a.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["attempts"] = [
                {
                    "index": 1,
                    "at": "2026-11-28T15:01:00+07:00",
                    "actor": "main-agent",
                    "taskId": "task-a",
                    "outcome": "refused",
                    "actionClass": "spend",
                }
            ]
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("denied-action", _rules(root))

    def test_invoked_without_id_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("valid_dependency", Path(temporary))
            path = root / "dispatch" / "task-b.jsonl"
            line = json.loads(path.read_text(encoding="utf-8"))
            line["invocationId"] = None
            path.write_text(json.dumps(line) + "\n", encoding="utf-8")
            self.assertIn("dispatch-evidence", _rules(root))

    def test_secret_is_rejected_without_revealing_it(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("secret_rejected", Path(temporary))
            errors = _errors(root)
            self.assertTrue(any(item["rule"] == "secret-pattern" for item in errors))
            rendered = json.dumps(errors)
            self.assertNotIn(FAKE_SECRET, rendered)
            self.assertNotIn(FAKE_HEADER, rendered)
            self.assertNotIn("PRIVATE KEY", rendered)

    def test_implemented_before_predecessor_verified_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-b.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["status"] = "IMPLEMENTED"
            task["reviewId"] = "review-b"
            task["transitions"].append(
                {
                    "from": "IN_PROGRESS",
                    "to": "IMPLEMENTED",
                    "at": "2026-11-28T15:06:00+07:00",
                    "actor": "main-agent",
                    "taskId": "task-b",
                    "reason": "reviewed",
                    "outcome": "implemented",
                }
            )
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("dependency-blocked", _rules(root))

    def test_retry_from_blocked_is_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("valid_dependency", Path(temporary))
            path = root / "tasks" / "task-b.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["transitions"].extend(
                [
                    {
                        "from": "IN_PROGRESS",
                        "to": "BLOCKED",
                        "at": "2026-11-28T15:06:00+07:00",
                        "actor": "main-agent",
                        "taskId": "task-b",
                        "reason": "failed",
                        "outcome": "blocked",
                    },
                    {
                        "from": "BLOCKED",
                        "to": "IN_PROGRESS",
                        "at": "2026-11-28T15:07:00+07:00",
                        "actor": "main-agent",
                        "taskId": "task-b",
                        "reason": "retry",
                        "outcome": "retried",
                    },
                ]
            )
            task["attempts"] = [
                {
                    "index": 1,
                    "at": "2026-11-28T15:05:00+07:00",
                    "actor": "main-agent",
                    "taskId": "task-b",
                    "outcome": "failed",
                    "actionClass": "local",
                    "cause": "local check failed",
                },
                {
                    "index": 2,
                    "at": "2026-11-28T15:07:00+07:00",
                    "actor": "main-agent",
                    "taskId": "task-b",
                    "outcome": "running",
                    "actionClass": "local",
                },
            ]
            path.write_text(json.dumps(task), encoding="utf-8")
            report = check_control_tree(root, PROJECT)
            self.assertTrue(report.ok, report.as_dict())

    def test_transition_requires_task_id_and_outcome(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-a.json"
            task = json.loads(path.read_text(encoding="utf-8"))
            task["transitions"][0].pop("taskId")
            task["transitions"][0].pop("outcome")
            path.write_text(json.dumps(task), encoding="utf-8")
            self.assertIn("schema-required", _rules(root))

    def test_checker_does_not_rewrite_an_invalid_record(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = _copy("blocked_dependency", Path(temporary))
            path = root / "tasks" / "task-b.json"
            before = path.read_text(encoding="utf-8")
            check_control_tree(root, PROJECT)
            self.assertEqual(before, path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
