# Component Design

- Project: `orchestration-engine`
- Task: ARCH-01
- Date: 2026-11-28
- No component is implemented.

The Main Agent is the coordinator. Names below are responsibilities, not new Cursor agents. The only invocable worker roles are the five allow-listed subagents in ADR-0015.

## Policy Gate

- Responsibility: stop an action in a denied class before any other component runs.
- Input: action class, target, and the ADR set.
- Output: `allow` or `deny` with the ADR id.
- Depends on: ADR-0008, ADR-0009, ADR-0010.
- Failure boundary: a deny writes nothing except a ledger line that names the class and the ADR. It does not store credentials that were offered.

## Intake Recorder

- Responsibility: persist the Client's text unchanged, label any paraphrase, and refuse executable tasks when no outcome is stated.
- Input: Client text, project id, date.
- Output: `control/intakes/<intake-id>.json`.
- Depends on: Control Store.
- Failure boundary: if the file is not written, no task is created.

## Analysis Recorder

- Responsibility: map the intake to brief capabilities or to out-of-scope, list gaps, and mark each gap blocking or deferrable.
- Input: intake id and the brief scope.
- Output: `control/analyses/<analysis-id>.json`.
- Depends on: Intake Recorder.
- Failure boundary: a blocking gap has an empty task list for that part. The component does not fill a business fact.

## Planner

- Responsibility: create one or more tasks when no blocking gap remains. A multi-capability request gets at least two tasks unless the analysis records the single-capability exception.
- Input: analysis id.
- Output: task records at `PENDING` with scope, exclusions, owner, dependencies or `none`, `allowedPaths`, acceptance, and verification method.
- Depends on: Analysis Recorder, Contract Store.
- Failure boundary: missing acceptance or verification method yields no assignable contract.

## Contract Store

- Responsibility: store the current contract and every prior material version with a date.
- Input: task id and the changed fields.
- Output: `contractVersions` on the task record. The previous snapshot stays in that array.
- Depends on: Control Store.
- Failure boundary: a write that would drop `contractVersions` is rejected.

## Dependency Guard

- Responsibility: classify each task as ready or waiting. Apply ADR-0012. Detect unknown dependency ids.
- Input: all task records for the active `projectId`.
- Output: two lists with no shared id.
- Depends on: Contract Store. Does not depend on a Cursor queue.
- Failure boundary: unknown id, blank required status, or unmet status yields waiting, not an exception that starts the task.

## Dispatcher

- Responsibility: assign a ready task to the Main Agent or to an allow-listed role. Record `invoked` and the invocation id. Refuse overlapping `allowedPaths` with any `IN_PROGRESS` task. If the preferred role cannot be invoked, record `invoked: false` and either keep `PENDING` or assign the Main Agent.
- Input: ready task, allow-list, current in-progress paths, runtime invocation result.
- Output: `control/dispatch/<task-id>.jsonl` line.
- Depends on: Dependency Guard, ADR-0015.
- Failure boundary: no invocation id means `invoked` is false. A document-only role name is not an assignee.

## Execution Ledger

- Responsibility: append transitions and attempts. On failure, store the cause and set `BLOCKED`. Do not leave the task `IN_PROGRESS`. A later allowed retry is a new transition from `BLOCKED` to `IN_PROGRESS`. `PENDING` is only the status before the first start. Apply ADR-0014.
- Input: attempt result.
- Output: `transitions[]` and `attempts[]`.
- Depends on: Control Store.
- Failure boundary: a second retry past `maxAttempts` is not created. A paid attempt is not created.

## Integrator

- Responsibility: write a review before `IMPLEMENTED`. Name every contributing task id. Keep both values when they conflict.
- Input: worker artifacts and the contract.
- Output: `control/reviews/<task-id>.json`, then a transition.
- Depends on: Execution Ledger.
- Failure boundary: no review, no `IMPLEMENTED`.

## QA Gate

- Responsibility: require a different invocation id, the contracted method, and PASS or FAIL with a summary. FAIL clears `VERIFIED`.
- Input: QA invocation result.
- Output: `control/qa/<task-id>.json`.
- Depends on: Integrator, ADR-0015. The usual worker is `quality-director` when that invocation exists.
- Failure boundary: same invocation id as authoring never yields `VERIFIED`. If no second invocation can be run, the task stays below `VERIFIED`.

## Acceptance Gate

- Responsibility: store the Client decision that sets `ACCEPTED`.
- Input: a Client statement naming the task or release.
- Output: transition to `ACCEPTED` plus the statement reference.
- Depends on: QA Gate having already reached `VERIFIED` for product acceptance under ADR-0007.
- Failure boundary: an agent sentence is not a Client decision.

## Recovery Reader

- Responsibility: at session open, read the projection, the JSON, `git status`, and `git log -1`. On mismatch or a missing handoff, write `control/recovery/<id>.json` before any other project edit.
- Input: those four sources.
- Output: a recovery record and then an aligned projection.
- Depends on: Control Store and git. Does not depend on `/org-resume`.
- Failure boundary: edits before the recovery record are a failed resume.

## Projection Writer

- Responsibility: write `SESSION_HANDOFF.md` and the status section of `PROJECT_STATE.md` from the JSON: project id, phase, one next action, and the ready, active, and blocked ids.
- Input: control records.
- Output: those Markdown files.
- Depends on: the records it summarizes.
- Failure boundary: if the summary cannot name one next action, it writes the blocking gap id as that one action and does not invent a second immediate program.

## Control Store

- Responsibility: read and write JSON for the active project only.
- Input: `projectId`.
- Output: files under `projects/<project-id>/control/`.
- Depends on: the filesystem and git.
- Failure boundary: a record with the wrong `projectId`, invalid JSON, or a secret pattern is not a successful write.

## Checker

- Responsibility: when implemented, run the predicates for the components above and return pass or fail with the rule id.
- Input: the `control/` tree and a git snapshot summary.
- Output: a check report. It does not deploy or call the network.
- Depends on: Python 3 standard library. Observed interpreter: `Python 3.15.2`.
- Failure boundary: until this program exists, no component is entitled to mark its own automated check VERIFIED. An agent following the same rules by hand records `checker: absent`.

## Dependency diagram

```text
Policy Gate -> Recovery Reader -> Intake -> Analysis -> Planner
Planner -> Contract Store -> Dependency Guard -> Dispatcher
Dispatcher -> Execution Ledger -> Integrator -> QA Gate -> Acceptance Gate
QA Gate and Acceptance Gate -> Projection Writer
All writers -> Control Store
Checker reads Control Store and does not sit on the Client path
```

Workers called by Dispatcher are outside this chain. Their output enters at the Integrator.
