import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from console.data.guard import repository_root
from console.data.model import read_organization
from console.server import serve


KEY = "-----BEGIN FAKE PRIVATE KEY-----\nFAKE-NOT-A-REAL-KEY\n-----END FAKE PRIVATE KEY-----"
TOKEN = "ENV-ONLY-TOKEN-SHOULD-NOT-LEAK"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class ConsoleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        write(self.root / "README.md", "# Fixture Organization\n\nA local fixture for the console.\n")
        write(
            self.root / ".cursor" / "agents" / "quality-director.md",
            "---\nname: quality-director\ndescription: Checks evidence.\n---\n\n# Quality Director\n",
        )
        write(
            self.root / "projects" / "alpha" / "PROJECT_STATE.md",
            "# State\n\n- Current lifecycle phase: Development\n- Last updated: 2026-11-28\n\n## Verified summary\n\nAlpha has one recorded task.\n",
        )
        write(self.root / "projects" / "alpha" / "README.md", "# Alpha\n\nAlpha builds a local tool.\n")
        write(self.root / "projects" / "alpha" / "REQUIREMENTS.md", "# Alpha requirements\n\nContext only.\n")
        write(self.root / "projects" / "alpha" / ".env", f"TOKEN={TOKEN}\n")
        write(
            self.root / "projects" / "alpha" / "WORK_LOG.md",
            "# Work Log\n\n## 2026-11-28 — Alpha recorded\n\n- Detail that is not a separate event.\n",
        )
        write(
            self.root / "projects" / "alpha" / "RISKS_AND_ISSUES.md",
            "# Risks\n\n| ID | Status | Description |\n|---|---|---|\n| R-1 | OPEN | A recorded risk. |\n",
        )
        task = {
            "projectId": "alpha",
            "taskId": "alpha-task",
            "objective": "Record a fixture task",
            "owner": "engineering-architect",
            "dependsOn": ["alpha-base"],
            "status": "BLOCKED",
            "contractVersions": [{"createdAt": "2026-11-28"}],
            "attempts": [{"index": 1, "outcome": "failed", "cause": "Waiting on a predecessor"}],
            "transitions": [
                {"from": None, "to": "PENDING", "at": "2026-11-28T01:00:00Z", "reason": "created"},
                {"from": "IN_PROGRESS", "to": "BLOCKED", "at": "2026-11-28T02:00:00Z", "reason": "predecessor missing"},
            ],
        }
        write(self.root / "projects" / "alpha" / "control" / "tasks" / "alpha-task.json", json.dumps(task))
        write(
            self.root / "projects" / "alpha" / "control" / "tasks" / "broken.json",
            "{not json " + KEY,
        )
        packet = {
            "dispatchId": "dispatch-alpha-task-1",
            "taskId": "alpha-task",
            "agentRole": "engineering-architect",
            "status": "prepared",
            "contractVersion": 1,
            "invocationId": None,
            "result": None,
            "evidence": None,
        }
        write(
            self.root / "projects" / "alpha" / "control" / "dispatch" / "packets" / "dispatch-alpha-task-1.json",
            json.dumps(packet),
        )
        write(self.root / "projects" / "beta" / "CLIENT_BRIEF.md", "# Beta\n\nBeta has no control records.\n")
        write(self.root / "projects" / "project-template" / "PROJECT_STATE.md", "# Template\n")
        write(self.root / "projects" / "notes" / "scratch.txt", "not a project\n")
        self.server = serve(self.root, 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def get(self, path: str) -> tuple[int, object, str]:
        try:
            with urllib.request.urlopen(self.base + path) as response:
                body = response.read().decode("utf-8")
                content_type = response.headers.get("Content-Type", "")
                if "json" in content_type:
                    return response.status, json.loads(body), body
                return response.status, body, body
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8")
            error.close()
            try:
                parsed = json.loads(body)
            except json.JSONDecodeError:
                parsed = body
            return error.code, parsed, body

    def request(self, method: str, path: str) -> tuple[int, dict]:
        req = urllib.request.Request(self.base + path, method=method, data=b"{}")
        try:
            with urllib.request.urlopen(req) as response:
                return response.status, json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            payload = json.loads(error.read().decode("utf-8"))
            error.close()
            return error.code, payload

    def test_server_binds_loopback_and_serves_ui(self) -> None:
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        status, body, _raw = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("Organization Console", body)
        self.assertNotIn("https://", body)
        css_status, css, _raw_css = self.get("/css/app.css")
        self.assertEqual(css_status, 200)
        self.assertNotIn("http://", css)
        self.assertNotIn("https://", css)

    def test_discovery_counts_and_empty_project(self) -> None:
        _status, org, raw = self.get("/api/organization")
        self.assertEqual(org["name"], "Fixture Organization")
        self.assertEqual(org["projectCount"], 2)
        self.assertEqual(org["configuredAgentCount"], 1)
        self.assertIsNone(org["runningAgentCount"])
        self.assertEqual(org["runningAgentStatus"], "Unknown")
        self.assertEqual(org["taskCounts"]["BLOCKED"], 1)
        self.assertEqual(org["taskTotal"], 1)
        self.assertEqual(org["dispatchCounts"]["prepared"], 1)
        self.assertNotIn(TOKEN, raw)
        self.assertNotIn("FAKE-NOT-A-REAL-KEY", raw)
        self.assertNotIn("BEGIN", raw)
        ids = {project["id"] for project in org["projects"]}
        self.assertEqual(ids, {"alpha", "beta"})

    def test_task_dispatch_and_activity_are_recorded_values(self) -> None:
        _status, tasks, _raw = self.get("/api/projects/alpha/tasks")
        self.assertEqual(tasks["tasks"][0]["taskId"], "alpha-task")
        self.assertEqual(tasks["tasks"][0]["status"], "BLOCKED")
        self.assertEqual(tasks["tasks"][0]["contractVersion"], 1)
        self.assertEqual(tasks["tasks"][0]["dependsOn"], ["alpha-base"])
        self.assertEqual(tasks["tasks"][0]["blocker"], "Waiting on a predecessor")
        self.assertTrue(any("invalid JSON" in warning or "secret" in warning for warning in tasks["warnings"]))
        _status, dispatches, _raw = self.get("/api/projects/alpha/dispatches")
        self.assertEqual(dispatches["dispatches"][0]["dispatchStatus"], "prepared")
        self.assertIsNone(dispatches["dispatches"][0]["invocationId"])
        _status, beta, _raw = self.get("/api/projects/beta/tasks")
        self.assertEqual(beta["tasks"], [])
        self.assertIn("absent", " ".join(beta["warnings"]))
        _status, beta_dispatch, _raw = self.get("/api/projects/beta/dispatches")
        self.assertEqual(beta_dispatch["dispatches"], [])
        _status, activity, _raw = self.get("/api/activity")
        recorded = [event for event in activity["events"] if event["title"] == "Alpha recorded"]
        self.assertEqual(recorded[0]["at"], "2026-11-28")
        self.assertEqual(recorded[0]["atPrecision"], "date")
        self.assertNotIn("T", recorded[0]["at"])

    def test_invalid_ids_traversal_and_writes_are_rejected(self) -> None:
        status, payload, raw = self.get("/api/projects/%2e%2e")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "path-rejected")
        self.assertNotIn("Fixture Organization", raw)
        status, payload, _raw = self.get("/api/projects/nope%20id")
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["code"], "invalid-project-id")
        status, payload, _raw = self.get("/api/projects/missing")
        self.assertEqual(status, 404)
        status, payload, _raw = self.get("/css/../server.py")
        self.assertEqual(status, 400)
        status, payload = self.request("POST", "/api/projects")
        self.assertEqual(status, 405)
        self.assertEqual(payload["error"]["code"], "read-only")

    def test_agents_are_configured_and_not_running(self) -> None:
        _status, payload, raw = self.get("/api/agents")
        self.assertEqual(payload["agents"][0]["configurationStatus"], "Configured")
        self.assertEqual(payload["agents"][0]["runtimeStatus"], "Unknown")
        self.assertNotIn("Online", raw)
        self.assertNotIn("Running", raw)

    def test_real_repository_reads_without_inventing_tasks(self) -> None:
        org = read_organization(repository_root())
        self.assertEqual(org["name"], "Personal Autonomous Software Engineering Organization")
        self.assertIsNone(org["runningAgentCount"])
        self.assertIn("orchestration-engine", {project["id"] for project in org["projects"]})
        self.assertGreaterEqual(org["configuredAgentCount"], 1)
        self.assertIsInstance(org["taskTotal"], int)


if __name__ == "__main__":
    unittest.main()
