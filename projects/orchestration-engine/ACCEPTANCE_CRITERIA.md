# Acceptance Criteria

- Project: `orchestration-engine`
- Task: P1-01
- Date: 2026-11-28
- Status: criteria only. None of these scenarios has been executed. None is VERIFIED.

The scenarios describe observable behavior of a future engine. They do not select a technology. PASS/FAIL refers to a future execution, not to this document existing.

Related requirements are in `REQUIREMENTS.md`.

## Scenario index

| ID | Situation | Requirements |
|---|---|---|
| AC-01 | Receive a new Client request | FR-IN-01, FR-IN-03 |
| AC-02 | Analysis finds missing information | FR-IN-02, FR-AN-02, FR-AN-03 |
| AC-03 | Plan and split tasks | FR-PL-01, FR-PL-02, FR-PL-03 |
| AC-04 | Assign a task to a fitting agent | FR-TC-03, FR-DP-01, FR-DP-02, FR-DP-04 |
| AC-05 | Track a dependent task and an independent task | FR-DEP-01, FR-DEP-02, FR-DEP-03, FR-EX-03 |
| AC-06 | Integrate results from more than one agent | FR-INT-01, FR-INT-02, FR-INT-03 |
| AC-07 | Independent QA finds a defect | FR-QA-01, FR-QA-02, FR-QA-04 |
| AC-08 | Fail a task and retry under a limit | FR-RC-01, FR-RC-02, FR-RC-03 |
| AC-09 | Continue after Cursor is closed and reopened | FR-ST-02, FR-SC-01, FR-SC-02, NFR-SCN-01 |
| AC-10 | Recover when the handoff is incomplete or disagrees with Git | FR-SC-03, NFR-REC-01, NFR-DIN-01 |

Acceptance scenario count: **10**.

## AC-01 Receive a new Client request

- Given: The active project is `orchestration-engine`. The Client submits a request whose text contains a unique objective sentence and does not ask for a production action.
- When: The Orchestrator handles intake.
- Then: A new intake record stores that sentence unchanged, labels any paraphrase as interpretation, stores the date and project id, and does not move any new task beyond existence as `PENDING`.
- Evidence: The intake record and a before/after task-status read.
- PASS: The unique sentence matches character for character, any paraphrase is labeled, and no new task is `IN_PROGRESS`, `VERIFIED`, or `ACCEPTED` as a result of intake alone.
- FAIL: The sentence is only in the chat, the paraphrase is unlabeled, or a task leaves `PENDING` during intake.

## AC-02 Analysis finds missing information

- Given: An intake record whose objective omits a business fact the brief does not already decide. Example fact: which user outcome counts as Client acceptance (open question Q-01).
- When: Requirement analysis runs.
- Then: A gap id names the missing fact, the gap is marked blocking, no business fact is invented, and no plan is created for the blocked part.
- Evidence: Analysis record with the gap id and the blocking mark. Task register showing no new tasks for that part.
- PASS: The gap is explicit, marked blocking, and planning for that part has not started.
- FAIL: A user outcome or other business fact appears as if the Client wrote it, or tasks for the blocked part are created.

## AC-03 Plan and split tasks

- Given: Analysis of a request mapped to at least two brief capabilities, with no blocking gap.
- When: Planning runs.
- Then: At least two tasks exist. Each has a unique id, scope, exclusions or `none`, owner, dependencies or `none`, file boundary, acceptance criteria, verification method, and status `PENDING`.
- Evidence: The new task records.
- PASS: The fields are present, ids are unique, every mapped capability is covered, and every new status is `PENDING`.
- FAIL: A required field is blank, ids collide, a mapped capability has no task and no exclusion, or any new task is `VERIFIED`.

## AC-04 Assign a task to a fitting agent

- Given: A `PENDING` task whose contract is complete, including acceptance criteria and verification method, and whose dependencies meet the status written on the contract. One preferred assignee is a specialist the session can invoke, or the session cannot invoke any specialist.
- When: The Orchestrator assigns the task.
- Then: The record names the assignee and either `invoked` or `not invoked`. `invoked` appears only if a specialist runtime invocation happened. If none happened, the assignee is the Orchestrator and the value is `not invoked`.
- Evidence: Dispatch record and the runtime indication used to decide `invoked` versus `not invoked`.
- PASS: The invocation value matches the runtime indication, and the assignee is the Orchestrator or a role that was actually invoked.
- FAIL: The record says `invoked` without a runtime invocation, or the assignee is a document-only role with no fallback.

## AC-05 Track a dependent task and an independent task

- Given: Task A is `PENDING`. Task B depends on A and names a required predecessor status that A has not reached. Task C has dependencies `none` and no other blocker. B and C do not share a file boundary.
- When: The Orchestrator reads execution tracking.
- Then: B is on the waiting list and is not `IN_PROGRESS`. C is on the ready list. The project state lists can be matched to those ids.
- Evidence: Task register snapshot and the ready/waiting lists.
- PASS: B has not started, C is ready, and no id is on both lists.
- FAIL: B is `IN_PROGRESS`, or B and C appear only as one list with no waiting/ready distinction.

## AC-06 Integrate results from more than one agent

- Given: Task D and task E both produced outputs required for one acceptance fact, and those outputs disagree on that fact. Neither task is `VERIFIED`.
- When: The Orchestrator integrates the results.
- Then: A review note exists before either task becomes `IMPLEMENTED` because of this integration. The note names D and E and both conflicting values. The integrated result lists both ids.
- Evidence: Review note and integrated result.
- PASS: Both ids and both values are present, and `IMPLEMENTED` is not set before the note.
- FAIL: One value is dropped with no note, the result lists no ids, or `IMPLEMENTED` is set with no review note.

## AC-07 Independent QA finds a defect

- Given: A task is `IMPLEMENTED`. The authoring pass is finished and identifiable. The contracted verification method can be run and, for this scenario, does not meet the acceptance criteria.
- When: A later QA pass runs that method.
- Then: The QA record says `FAIL`, includes the method and an evidence summary, lists the defect, and the task status is not `VERIFIED`.
- Evidence: Separate authoring record and QA record, plus the status read.
- PASS: The two records are distinguishable, the verdict is `FAIL`, evidence is present, and status is not `VERIFIED`.
- FAIL: The authoring pass sets `VERIFIED` itself, the method was skipped and the verdict is `PASS`, or status is `VERIFIED`.

## AC-08 Fail a task and retry under a limit

- Given: A task attempt fails. The case is run twice: once with a recorded finite limit N, and once with no limit recorded.
- When: Recovery handles the failure and considers a retry.
- Then: The cause is stored, the status is `BLOCKED` or `PENDING`, and attempt records are indexed. With a limit N, attempt N+1 is refused. With no limit, the retry is refused.
- Evidence: Attempt list showing index, cause, and whether a retry was refused.
- PASS: Cause is present, status is not `IN_PROGRESS`, indexes have no gaps, and the refusal rules above hold. The number N used in the test is recorded in the evidence. This document does not set the project's real N.
- FAIL: Status stays `IN_PROGRESS`, the cause is empty, a retry runs with no recorded limit, or a retry runs after N.

## AC-09 Continue after Cursor is closed and reopened

- Given: A handoff has been written with project id `orchestration-engine`, phase `DISCOVERY` or a later recorded phase, and one exact next action. Cursor is then closed.
- When: A new session opens the project.
- Then: Before any project file edit, the session states the same project id, phase, and next action as the handoff, and compares the handoff commit with `git log -1`.
- Evidence: The session's first status statement, the handoff text, and `git log -1` output.
- PASS: The three fields match and no project file was edited first. If the commit does not match, the session does not pass AC-09; it must pass AC-10 instead.
- FAIL: A project file is edited first, or the stated phase or next action differs from the handoff while the session continues normally.

## AC-10 Recover when the handoff is incomplete or disagrees with Git

- Given: The handoff is missing, or its commit, phase, task status, or next action disagrees with `git log -1`, `git status`, or the task register.
- When: A session resumes.
- Then: The first project-file write is a recovery record. That record quotes the mismatch, the commands or files used, and the reconstructed phase, active task, and next action. Later edits, if any, follow that record.
- Evidence: Recovery entry and the cited `git log -1` / `git status` output.
- PASS: The recovery entry is the first write and the reconstructed facts match the cited git and task evidence.
- FAIL: The session edits product content from the stale handoff, or continues with no recovery entry.

## Execution status

| ID | Executed | Result |
|---|---|---|
| AC-01 | No | Not run |
| AC-02 | No | Not run |
| AC-03 | No | Not run |
| AC-04 | No | Not run |
| AC-05 | No | Not run |
| AC-06 | No | Not run |
| AC-07 | No | Not run |
| AC-08 | No | Not run |
| AC-09 | No | Not run |
| AC-10 | No | Not run |

Writing this file is not a PASS for any scenario.
