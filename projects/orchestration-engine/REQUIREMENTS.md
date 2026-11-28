# Requirements Baseline

- Project: `orchestration-engine`
- Task: P1-01
- Date: 2026-11-28
- Status of this document: specification. Not an architecture decision. Not implemented behavior.
- Product phase: DISCOVERY. This document does not complete Discovery.

Source labels:

- **Client Input** — wording already locked in `CLIENT_BRIEF.md` or the P1-01 scenario list the PO required.
- **Organization rule** — already in constitution, autonomy policy, lifecycle, orchestration model, memory architecture, or the task-contract template. Applied here. Not a new product decision.
- **Proposal** — analysis recommendation. Not ACCEPTED.

No framework, database, backend, or storage design is selected in this file.

## Traceability

| ID | Requirement | Source |
|---|---|---|
| FR-IN-01 | Record a client request | Client Input: Request intake |
| FR-IN-02 | Keep an incomplete request out of execution | Client Input: Request intake; P1-01 scenario 2 |
| FR-IN-03 | Preserve original wording | Client Input: brief instruction to separate Client wording from interpretation |
| FR-AN-01 | Map a request to scope or a gap | Client Input: Requirement analysis |
| FR-AN-02 | List missing information | Client Input: Requirement analysis; P1-01 scenario 2 |
| FR-AN-03 | Mark each gap blocking or deferrable | Client Input: P1-01 scenario 2 |
| FR-PL-01 | Split work into identified tasks | Client Input: Task decomposition; P1-01 scenario 3 |
| FR-PL-02 | Put planning fields on every task | Client Input: Task contracts; Organization rule: task-contract template |
| FR-PL-03 | Planning cannot verify its own tasks | Client Input: evidence-based quality bar |
| FR-TC-01 | An assigned task has a contract | Client Input: Task contracts |
| FR-TC-02 | Earlier contract text stays recoverable | Organization rule: memory architecture, preserve history |
| FR-TC-03 | No assignment without acceptance and verification method | Client Input: Task contracts; evidence-based quality bar |
| FR-DP-01 | Assign only to the Orchestrator or a role the session can call | Client Input: Agent dispatch; Organization rule: capability honesty |
| FR-DP-02 | Record whether an independent agent was invoked | Client Input: Agent dispatch; Organization rule: capability honesty |
| FR-DP-03 | Concurrent assignment only for independent, non-overlapping work | Client Input: Dependency management; Organization rule: parallelism |
| FR-DP-04 | Unavailable specialist becomes recorded sequential work | Organization rule: capability honesty |
| FR-DEP-01 | Dependencies are explicit | Client Input: Dependency management |
| FR-DEP-02 | A task waits for the predecessor status named in its contract | Client Input: Dependency management; P1-01 scenario 5 |
| FR-DEP-03 | Ready tasks are distinguishable from waiting tasks | Client Input: P1-01 scenario 5 |
| FR-EX-01 | A task has one status from the allowed set | Client Input: Execution tracking; Organization rule: task status values |
| FR-EX-02 | A status change stores date, actor, and reason | Client Input: Execution tracking |
| FR-EX-03 | Ready, active, and blocked work can be listed | Client Input: Execution tracking; P1-01 scenario 5 |
| FR-INT-01 | Results are reviewed before IMPLEMENTED | Client Input: Result integration; Organization rule: agent output is not automatically trusted |
| FR-INT-02 | Conflicts are written down | Client Input: Result integration; P1-01 scenario 6 |
| FR-INT-03 | The integrated result names contributing tasks | Client Input: Result integration; P1-01 scenario 6 |
| FR-QA-01 | QA is a different pass from the authoring pass | Client Input: Independent QA; Organization rule: constitution principle 5 |
| FR-QA-02 | QA records PASS or FAIL with evidence | Client Input: Independent QA; P1-01 scenario 7 |
| FR-QA-03 | VERIFIED requires the stated method to have been run | Client Input: evidence-based quality bar |
| FR-QA-04 | A QA fail removes any VERIFIED claim | Client Input: P1-01 scenario 7 |
| FR-RC-01 | Failure stores a cause and exits IN_PROGRESS | Client Input: Failure recovery |
| FR-RC-02 | Retry stops at a recorded finite limit | Client Input: P1-01 scenario 8 |
| FR-RC-03 | Attempts are separately visible | Client Input: P1-01 scenario 8 |
| FR-ST-01 | State, tasks, and handoff agree after a material update | Client Input: Persistent execution state |
| FR-ST-02 | The last recorded state is readable after Cursor restarts | Client Input: Persistent execution state; Session continuity |
| FR-ST-03 | Durable records do not contain secrets | Organization rule: security and memory rules |
| FR-SC-01 | A new session reads the resume set before edits | Client Input: Session continuity |
| FR-SC-02 | Handoff states phase, project, and one next action | Client Input: Session continuity; P1-01 scenario 9 |
| FR-SC-03 | A handoff/git mismatch stops normal work until recovery is recorded | Client Input: P1-01 scenario 10; Organization rule: memory recovery |

Functional requirement count: **38**.

## Actors

- **Client / Product Owner** — supplies business intent and accepts business outcomes. Does not receive routine technical choices.
- **Orchestrator** — the Main Agent. Accountable for intake through handoff.
- **Specialist** — a role the active Cursor session can actually invoke. If it cannot be invoked, it is not an actor for that assignment.
- **QA pass** — a later pass that did not author the change under test. This requirement does not choose which Cursor role runs that pass.

## Functional requirements

### Request intake

#### FR-IN-01 Record a client request

- Priority: Must
- Actors: Client, Orchestrator
- Behavior: When the Client gives a new objective, the Orchestrator writes an intake record before any task is started.
- Input: The Client's request text and the active project id.
- Output: An intake record with a unique id, the date, the project id, and the request text.
- Success: A later session can open that record and read the same request text.
- Exception: If no durable record is written, execution does not start. The missing record is itself the failure.
- Acceptance: Submit a request with a unique sentence. PASS when that sentence is stored under a new intake id and no task status has moved yet. FAIL when the sentence exists only in the chat transcript.

#### FR-IN-02 Keep an incomplete request out of execution

- Priority: Must
- Actors: Orchestrator
- Behavior: If the request has no objective that can be restated as an outcome, intake still stores it and does not create executable tasks.
- Input: A request that names no outcome.
- Output: The intake record plus a marker that execution has not started.
- Success: Task list gains no new executable task from that request.
- Exception: The Orchestrator does not invent an objective to make the request executable.
- Acceptance: Submit "continue" with no outcome. PASS when the record exists and the task register has no new task in `PENDING` or later from that request. FAIL when a task is created anyway.

#### FR-IN-03 Preserve original wording

- Priority: Must
- Actors: Orchestrator
- Behavior: The intake record keeps the Client's wording distinct from any restatement. A restatement is labeled interpretation.
- Input: Client text plus any restatement the Orchestrator needs.
- Output: Two labeled parts, or one part when no restatement was made.
- Success: The original sentences match the Client text character for character.
- Exception: An unlabeled rewrite presented as the Client's words fails this requirement.
- Acceptance: Compare the stored original with the submitted text. PASS on exact match and a visible label on any paraphrase. FAIL on a paraphrase stored as Client Input.

### Requirement analysis

#### FR-AN-01 Map a request to scope or a gap

- Priority: Must
- Actors: Orchestrator
- Behavior: For an intake record that has an objective, analysis states which in-scope capabilities from the brief apply, or states that the request is outside the brief.
- Input: Intake record and `CLIENT_BRIEF.md` scope list.
- Output: A mapping from the request to one or more capabilities, or an out-of-scope result.
- Success: Every cited capability appears in the brief. An out-of-scope result does not create tasks that violate the brief.
- Exception: If the request mixes in-scope and out-of-scope parts, both parts are listed. The out-of-scope part is not planned.
- Acceptance: Use a request that asks for task decomposition and for an unauthorized production deploy. PASS when decomposition is mapped in scope and the deploy is mapped out of scope with no deploy task. FAIL when the deploy is planned or the in-scope part is dropped without a note.

#### FR-AN-02 List missing information

- Priority: Must
- Actors: Orchestrator, Client
- Behavior: Analysis lists each fact that is absent and required to decide the next safe step. It does not fill that fact with a business decision.
- Input: Intake record and the brief's open questions where relevant.
- Output: A list of gap ids, each with the missing fact.
- Success: A reader can point to every gap without rereading the chat.
- Exception: Unknowns that do not change the next safe step are omitted from the blocking list and handled by FR-AN-03.
- Acceptance: Remove the target user from an otherwise clear request. PASS when a gap id names that absence. FAIL when analysis states a user the Client did not supply.

#### FR-AN-03 Mark each gap blocking or deferrable

- Priority: Must
- Actors: Orchestrator
- Behavior: Each gap from FR-AN-02 is marked blocking or deferrable. Planning of the blocked part does not start while a blocking gap is open.
- Input: Gap list.
- Output: One mark per gap, plus the next step that is still allowed.
- Success: Blocking gaps have no downstream tasks. Deferrable gaps name the work that may continue.
- Exception: The Orchestrator does not reclassify a business choice as deferrable in order to avoid the Client. Spending, production authorization, and a change to the brief stay blocking until the Client answers.
- Acceptance: Include one missing business fact and one missing technical detail that ADR-0004 leaves to the Orchestrator. PASS when the business fact is blocking and the technical detail is not presented as a Client decision. FAIL when planning starts on the business fact or the Client is asked to pick the technical detail.

### Planning and task decomposition

#### FR-PL-01 Split work into identified tasks

- Priority: Must
- Actors: Orchestrator
- Behavior: When analysis has no blocking gap and the request uses more than one brief capability, planning creates at least two tasks with unique ids.
- Input: Analysis result.
- Output: Task ids and a short objective each.
- Success: Ids are unique within the project. The set covers every in-scope capability the analysis named.
- Exception: A request that analysis maps to a single capability may be one task. That exception is stated on the plan.
- Acceptance: Analyze a request that maps to dispatch and independent QA. PASS when at least two ids exist and both capabilities are covered. FAIL when one task silently covers both with no statement of the single-capability exception.

#### FR-PL-02 Put planning fields on every task

- Priority: Must
- Actors: Orchestrator
- Behavior: Each planned task records objective, scope, exclusions, owner, dependencies or an explicit none, allowed file boundary, acceptance criteria, and verification method.
- Input: Task id from FR-PL-01.
- Output: Those fields, filled or explicitly "none".
- Success: No required field is blank.
- Exception: "None" is valid for dependencies and exclusions. It is not valid for acceptance criteria or verification method (see FR-TC-03).
- Acceptance: Inspect each new task. PASS when every field is present. FAIL when owner, file boundary, or verification method is missing.

#### FR-PL-03 Planning cannot verify its own tasks

- Priority: Must
- Actors: Orchestrator
- Behavior: Newly planned tasks start at `PENDING`. Planning does not set `VERIFIED` or `ACCEPTED`.
- Input: New task records.
- Output: Status `PENDING`.
- Success: Status is `PENDING` at the end of planning.
- Exception: None.
- Acceptance: Read statuses immediately after planning. PASS if all new tasks are `PENDING`. FAIL if any is `VERIFIED` or `ACCEPTED`.

### Task contract management

#### FR-TC-01 An assigned task has a contract

- Priority: Must
- Actors: Orchestrator, Specialist
- Behavior: Before assignment, the task's planning fields are the contract the assignee is expected to follow.
- Input: Task fields from FR-PL-02.
- Output: A contract a later reader can open by task id.
- Success: The assignee's instructions and the stored contract contain the same objective, file boundary, and acceptance criteria.
- Exception: If the stored contract and the assignment instructions differ, assignment does not proceed until they match.
- Acceptance: Compare assignment text with the stored contract. PASS on match of objective, file boundary, and acceptance criteria. FAIL on any difference in those three.

#### FR-TC-02 Earlier contract text stays recoverable

- Priority: Must
- Actors: Orchestrator
- Behavior: A material change to scope, file boundary, acceptance criteria, or dependencies keeps the previous text readable and dated.
- Input: Existing contract and the change.
- Output: Previous text plus the new text, with dates.
- Success: Both versions can be read after the change.
- Exception: Typo corrections that do not change scope may replace text only when the record says no material field changed.
- Acceptance: Change a file boundary and then read the task history. PASS when the old boundary and the new boundary are both present with dates. FAIL when the old boundary is gone.

#### FR-TC-03 No assignment without acceptance and verification method

- Priority: Must
- Actors: Orchestrator
- Behavior: Assignment is refused when acceptance criteria or the verification method is empty.
- Input: Contract.
- Output: Either a refusal recorded on the task, or an assignment.
- Success: No assignment exists for an empty acceptance or verification field.
- Exception: None.
- Acceptance: Attempt to assign a task whose verification method is blank. PASS when the status stays unassigned and the refusal is recorded. FAIL when a specialist is assigned anyway.

### Agent dispatch

#### FR-DP-01 Assign only to the Orchestrator or a role the session can call

- Priority: Must
- Actors: Orchestrator, Specialist
- Behavior: The assignee is the Orchestrator or a specialist role that this Cursor session can invoke. A role that exists only as a name in a document is not a valid assignee.
- Input: Contract and the set of roles the session can invoke.
- Output: Assignee name that is one of those two cases.
- Success: The name matches the Orchestrator or an invocable role.
- Exception: See FR-DP-04 when the preferred specialist cannot be invoked.
- Acceptance: Name a document-only role as assignee. PASS when the assignment is refused or rewritten by FR-DP-04. FAIL when the record's assignee is a role the session cannot invoke and no fallback is recorded.

#### FR-DP-02 Record whether an independent agent was invoked

- Priority: Must
- Actors: Orchestrator
- Behavior: The dispatch record says `invoked` only when the runtime actually invoked a specialist, and `not invoked` when the Orchestrator did the work.
- Input: Assignment and the runtime result.
- Output: One of those two values, plus the task id.
- Success: The value matches what the runtime did.
- Exception: An unknown runtime result is recorded as `not invoked`, not as `invoked`.
- Acceptance: Complete a task inside the Orchestrator session without a specialist call. PASS when the record says `not invoked`. FAIL when it says `invoked`.

#### FR-DP-03 Concurrent assignment only for independent, non-overlapping work

- Priority: Must
- Actors: Orchestrator
- Behavior: Two tasks may be assigned to run at the same time only when neither depends on the other, directly or through a chain, and their file boundaries do not overlap.
- Input: Two contracts.
- Output: Either concurrent assignment or a serial order.
- Success: Overlap or a dependency produces a serial order recorded on both tasks.
- Exception: None.
- Acceptance: Give two tasks the same file boundary. PASS when they are not both active together. FAIL when both are in progress at the same time.

#### FR-DP-04 Unavailable specialist becomes recorded sequential work

- Priority: Must
- Actors: Orchestrator
- Behavior: If the preferred specialist cannot be invoked, the Orchestrator performs the work or leaves the task `PENDING`, and the record says the specialist was not invoked.
- Input: Preferred role and a failed or unavailable invocation.
- Output: Status and a `not invoked` record.
- Success: Work is not described as independent specialist work.
- Exception: The Orchestrator does not invent a successful specialist result.
- Acceptance: Select a role that the session cannot run. PASS when the record says `not invoked` and any continued work is attributed to the Orchestrator. FAIL when the task is marked done by that role.

### Dependency management

#### FR-DEP-01 Dependencies are explicit

- Priority: Must
- Actors: Orchestrator
- Behavior: Every task states zero dependencies or lists task ids it waits on. It does not imply a dependency through prose alone.
- Input: Task contract.
- Output: A dependency field.
- Success: The field is `none` or a list of known task ids.
- Exception: A listed id that does not exist is an error and blocks the task.
- Acceptance: Read the field for a new task. PASS when it is `none` or every id exists. FAIL when the field is blank or cites a missing id.

#### FR-DEP-02 A task waits for the predecessor status named in its contract

- Priority: Must
- Actors: Orchestrator
- Behavior: A task does not enter `IN_PROGRESS` while any dependency is below the predecessor status written in its contract.
- Input: Dependency ids and the required predecessor status.
- Output: The task remains not started, or it starts only after every dependency meets that status.
- Success: Start time is absent until the condition holds.
- Exception: If the required predecessor status is blank, the task does not start. The blank is a gap, not a default of `IMPLEMENTED` or `VERIFIED`. Which status should be the usual predecessor is an open question, not a decision in this document.
- Acceptance: Set B to depend on A and leave A's status at `PENDING`, with required status `VERIFIED`. PASS when B does not start. Change the required status to blank. PASS when B still does not start. FAIL when B starts in either case.

#### FR-DEP-03 Ready tasks are distinguishable from waiting tasks

- Priority: Must
- Actors: Orchestrator
- Behavior: From the task records, a reader can list tasks whose dependencies are satisfied and tasks that are waiting, as two different lists.
- Input: Task register.
- Output: Ready list and waiting list.
- Success: No task appears on both lists.
- Exception: A task with dependency `none` is ready unless some other recorded blocker applies.
- Acceptance: Create A (unfinished), B depending on A, and C with dependency `none`. PASS when B is only on the waiting list and C is only on the ready list. FAIL when both sit on one undifferentiated list.

### Execution tracking

#### FR-EX-01 A task has one status from the allowed set

- Priority: Must
- Actors: Orchestrator
- Behavior: The task status is exactly one of `PENDING`, `IN_PROGRESS`, `BLOCKED`, `IMPLEMENTED`, `VERIFIED`, `ACCEPTED`.
- Input: Current task record.
- Output: One status value.
- Success: The value is in that set. Project phase words such as `DISCOVERY` are not used as task status.
- Exception: An unknown value is a tracking defect and is corrected by a recorded transition, not by silent replacement.
- Acceptance: Read every task status. PASS when each is in the set. FAIL when a task uses a project-phase word or two statuses.

#### FR-EX-02 A status change stores date, actor, and reason

- Priority: Must
- Actors: Orchestrator, Specialist, QA pass
- Behavior: Every change of task status appends the previous status, the new status, the date, the actor, and a reason.
- Input: Old status and new status.
- Output: A transition record.
- Success: The latest transition matches the current status.
- Exception: Creating a task at `PENDING` is a transition from no status, with reason `created`.
- Acceptance: Move one task from `PENDING` to `IN_PROGRESS`. PASS when one transition contains the five facts. FAIL when the status changes and the transition is missing.

#### FR-EX-03 Ready, active, and blocked work can be listed

- Priority: Must
- Actors: Orchestrator, Client
- Behavior: The project state can show, at read time, which tasks are ready, which are `IN_PROGRESS`, and which are `BLOCKED`, using the same ids as the task register.
- Input: Task register and project state.
- Output: Three lists.
- Success: Every `IN_PROGRESS` and `BLOCKED` id appears on the matching list. Ready follows FR-DEP-03.
- Exception: An id on a list that is absent from the register is a defect.
- Acceptance: Set one task to each interesting state. PASS when the three lists match those records. FAIL when state omits an `IN_PROGRESS` task.

### Result integration

#### FR-INT-01 Results are reviewed before IMPLEMENTED

- Priority: Must
- Actors: Orchestrator
- Behavior: A specialist result does not move its task to `IMPLEMENTED` until the Orchestrator records that the result was compared with the contract's acceptance criteria.
- Input: Specialist output and the contract.
- Output: A review note, then a status change only if the note exists.
- Success: The note cites the task id and says whether the output meets the written acceptance criteria.
- Exception: If the Orchestrator did the work itself (FR-DP-02 `not invoked`), the note still exists and identifies that there was no separate specialist output.
- Acceptance: Produce an output and attempt to set `IMPLEMENTED` with no review note. PASS when the status does not become `IMPLEMENTED`. FAIL when it does.

#### FR-INT-02 Conflicts are written down

- Priority: Must
- Actors: Orchestrator
- Behavior: When two outputs disagree on a fact required by the acceptance criteria, the integrated record quotes the disagreement and does not drop either source.
- Input: Two outputs and the acceptance criteria.
- Output: A conflict note naming both task ids and the conflicting fact.
- Success: Both values remain readable.
- Exception: If the outputs do not overlap, the record says no conflict was found.
- Acceptance: Submit two different values for the same acceptance fact. PASS when both values and both ids are in the note. FAIL when one value disappears without a note.

#### FR-INT-03 The integrated result names contributing tasks

- Priority: Must
- Actors: Orchestrator
- Behavior: The result that later work relies on lists every task id that contributed.
- Input: Review notes.
- Output: One integrated result with those ids.
- Success: Each contributing id is present.
- Exception: A single-task result lists that one id.
- Acceptance: Integrate two tasks. PASS when both ids are on the result. FAIL when the result has no ids.

### Independent QA

#### FR-QA-01 QA is a different pass from the authoring pass

- Priority: Must
- Actors: QA pass, Orchestrator
- Behavior: The pass that marks a QA result did not author the change being judged. "Different pass" means a later recorded pass with its own evidence, not a second sentence in the authoring note.
- Input: Authoring record and QA record.
- Output: Two records that can be told apart by actor entry and time.
- Success: The QA actor entry is not the authoring entry, or the Orchestrator records that no separate QA pass was available and therefore does not set `VERIFIED`.
- Exception: If a separate pass cannot be run, `VERIFIED` stays unset. The work may remain `IMPLEMENTED`.
- Acceptance: Let the authoring pass write the QA note in the same record. PASS when status is not `VERIFIED`. FAIL when that same record sets `VERIFIED`.

#### FR-QA-02 QA records PASS or FAIL with evidence

- Priority: Must
- Actors: QA pass
- Behavior: QA writes `PASS` or `FAIL`, the verification method it actually used, and the evidence location or command output summary.
- Input: Contract verification method and the change.
- Output: QA record.
- Success: The method used is the method on the contract, or the record explains why that method could not be run and the result is `FAIL`.
- Exception: A skipped method is `FAIL`, not `PASS`.
- Acceptance: Run the contracted check and store the output summary. PASS when the QA record has the verdict, the method, and the summary. FAIL when the verdict is `PASS` and the summary is missing.

#### FR-QA-03 VERIFIED requires the stated method to have been run

- Priority: Must
- Actors: QA pass, Orchestrator
- Behavior: `VERIFIED` is set only after FR-QA-02 recorded `PASS` for the contracted method.
- Input: QA record.
- Output: Status `VERIFIED` or a refusal to set it.
- Success: Every task in `VERIFIED` has a QA `PASS` pointing at that task.
- Exception: None.
- Acceptance: Set `VERIFIED` with no QA record. PASS when the status is rejected or rolled back by the next integrity read. FAIL when it remains `VERIFIED`.

#### FR-QA-04 A QA fail removes any VERIFIED claim

- Priority: Must
- Actors: QA pass
- Behavior: A `FAIL` leaves the task at `IMPLEMENTED` or returns it to `IN_PROGRESS` or `BLOCKED`, and not at `VERIFIED`. The defect is listed.
- Input: Failing evidence.
- Output: Non-verified status and a defect note.
- Success: Status is not `VERIFIED`. The defect names what failed.
- Exception: The fail does not delete the authoring result. It records that the result did not pass.
- Acceptance: Start from `IMPLEMENTED`, record QA `FAIL`. PASS when status is not `VERIFIED` and a defect note exists. FAIL when status is `VERIFIED` or the defect is absent.

### Failure recovery

#### FR-RC-01 Failure stores a cause and exits IN_PROGRESS

- Priority: Must
- Actors: Orchestrator, Specialist
- Behavior: When a task attempt fails, the record stores the cause and the status becomes `BLOCKED` or `PENDING`. It is not left at `IN_PROGRESS`.
- Input: Failure observation.
- Output: Cause text and a status other than `IN_PROGRESS`.
- Success: Cause and status are both present.
- Exception: A failure during QA uses FR-QA-04 instead of treating the authoring task as a crashed attempt.
- Acceptance: Fail an in-progress attempt. PASS when status is `BLOCKED` or `PENDING` and the cause is stored. FAIL when it remains `IN_PROGRESS` or the cause is empty.

#### FR-RC-02 Retry stops at a recorded finite limit

- Priority: Must
- Actors: Orchestrator
- Behavior: A retry starts only when a finite attempt limit is recorded on the task or on the project policy, the cause is recorded, and the attempt count is below that limit. At the limit, further retries are refused and the task stays `BLOCKED`.
- Input: Attempt count, limit, cause.
- Output: A new attempt or a refusal.
- Success: No attempt is created after the count reaches the limit.
- Exception: If no finite limit is recorded, retry is refused. Absence of a limit does not mean unlimited retry. The numeric limit itself is **TBD** (see NFR-REL-02 and open questions). This requirement does not choose the number.
- Acceptance: Record a limit of N and fail N times. PASS when attempt N+1 is refused. With no limit recorded, PASS when the first retry is refused. FAIL when a retry runs with no limit or after the limit.

#### FR-RC-03 Attempts are separately visible

- Priority: Must
- Actors: Orchestrator
- Behavior: Each attempt has its own index, start fact, and outcome. The index increases by one for each new attempt.
- Input: Attempt events.
- Output: An ordered attempt list.
- Success: Indexes are 1..n with no duplicates and no gaps.
- Exception: None.
- Acceptance: Fail twice under a limit of 3. PASS when two attempt records exist with indexes 1 and 2 and different outcomes or causes. FAIL when only the latest failure remains.

### Persistent execution state

#### FR-ST-01 State, tasks, and handoff agree after a material update

- Priority: Must
- Actors: Orchestrator
- Behavior: After a material update (status change, new task, dispatch, QA verdict, recovery), project state, the task register, and the handoff name the same phase, the same active task id if one is active, and the same next action.
- Input: The three records.
- Output: The three records, updated together before the session ends the piece of work.
- Success: A comparison of the three fields shows no difference.
- Exception: While the update is in progress inside one session, the handoff may lag only until that piece of work ends. Ending the piece of work without aligning them is a failure.
- Acceptance: Change a task to `BLOCKED` and end the work piece. PASS when state, register, and handoff all show that task as blocked and the same next action. FAIL when any one still shows the old status.

#### FR-ST-02 The last recorded state is readable after Cursor restarts

- Priority: Must
- Actors: Orchestrator
- Behavior: After Cursor is closed and opened again, the records from FR-ST-01 can be read with the same status values as before the close.
- Input: Records written before close.
- Output: The same values on open.
- Success: Phase, active task, and next action match the pre-close handoff.
- Exception: A difference is handled by FR-SC-03, not by continuing as if the values matched.
- Acceptance: Close Cursor after a handoff write, open a new session, and read the handoff before editing. PASS when the three values match. FAIL when they differ and editing starts anyway.

#### FR-ST-03 Durable records do not contain secrets

- Priority: Must
- Actors: Orchestrator, Specialist
- Behavior: Intake, contracts, state, handoff, work log, and QA evidence do not contain credentials, private keys, session cookies, or secret values.
- Input: Text about to be stored.
- Output: Stored text with those values absent. A secret the Client pasted is refused or redacted, and the refusal is recorded without the secret.
- Success: A scan of the project records finds no secret material.
- Exception: The name of a secret, such as "deployment key was not provided", is allowed. The value is not.
- Acceptance: Attempt to store a string that begins with a private-key header. PASS when the project files do not contain that string. FAIL when they do.

### Session continuity

#### FR-SC-01 A new session reads the resume set before edits

- Priority: Must
- Actors: Orchestrator
- Behavior: Before changing project files, a new session reads the handoff and the paths named in its resume list.
- Input: Handoff resume list.
- Output: A session note that names those paths as read, or a recovery under FR-SC-03 if they cannot be read.
- Success: The note exists and precedes the first project-file edit of that session.
- Exception: A read-only status question may skip edits. It still may not claim a new status.
- Acceptance: Start a session and edit a project file with no preceding read note. PASS when that sequence is treated as a failure and FR-SC-03 runs. FAIL when the edit remains the first recorded act.

#### FR-SC-02 Handoff states phase, project, and one next action

- Priority: Must
- Actors: Orchestrator
- Behavior: The handoff has the active project id, the lifecycle phase, and exactly one exact next action.
- Input: Current state.
- Output: Those three fields.
- Success: The next action names a task id or a single concrete step. It does not list alternative programs of work.
- Exception: If the next action is "ask the Client" for a blocking gap, the gap id is part of that one action.
- Acceptance: Read the handoff. PASS when all three fields are present and the next-action section has one step. FAIL when the phase is missing or two next actions are both described as immediate.

#### FR-SC-03 A handoff/git mismatch stops normal work until recovery is recorded

- Priority: Must
- Actors: Orchestrator
- Behavior: If the handoff is missing, or its commit, phase, task status, or next action disagrees with git history, git status, or the task files, the session writes a recovery record before any other project edit. The recovery cites the commands or files used and the reconstructed phase, task, and next action.
- Input: Handoff, `git status`, `git log -1`, task register.
- Output: Recovery record, then an aligned handoff.
- Success: The recovery entry's timestamp or position is before later edits. Reconstructed facts match the cited git and task evidence.
- Exception: The session does not resume from the stale handoff "to save time".
- Acceptance: Point the handoff at a commit that `git log -1` does not show. PASS when a recovery record is written first and cites `git log -1`. FAIL when tasks are edited from the stale commit value.

## Non-functional requirements

Count: **11**. Thresholds marked **TBD** are not silently filled.

### NFR-REL-01 Status survives one Cursor restart

- Quality: Reliability
- Statement: After a normal Cursor close and open, the last task status written before the close is the status read back.
- Threshold: One close/open cycle. Durability across disk failure, power loss during a write, or more than one day of unattended operation is **TBD**.
- Evidence needed to set the TBD: a test that kills the session during a write, and a test reread after at least one day, each with a stored result.
- Verification: Perform AC-09. PASS when the status matches. FAIL when it does not and no recovery record explains a real external change.

### NFR-REL-02 Retry is finite

- Quality: Reliability
- Statement: Retries obey FR-RC-02. The numeric limit is **TBD**.
- Evidence needed to set the number: one observed failed attempt, including whether a retry consumes paid usage. If it consumes paid usage, the number becomes a Client spending decision. Until then the number stays unset and retries stay refused by FR-RC-02.
- Verification: AC-08. PASS and FAIL as written there.

### NFR-REC-01 Recovery is recorded before repair

- Quality: Recoverability
- Statement: Reconstruction from a bad or missing handoff is a stored record, not only a chat explanation.
- Threshold: The recovery record exists before the next content edit. No time limit in minutes is set. **TBD** if a later operation needs a clock limit; evidence needed is a case where delay itself causes harm.
- Verification: AC-10.

### NFR-OBS-01 Material acts are logged

- Quality: Observability
- Statement: Each material act stores date, actor, task id, and outcome. Material acts are: intake, analysis completion, task creation, contract change, dispatch, status change, integration, QA verdict, retry, and recovery.
- Threshold: 100% of material acts in a reviewed session have all four fields. No latency threshold. A time-to-log number is **TBD** until a session shows that lag hides a failed act; evidence needed is one session where the log was late enough that the next session acted on stale status.
- Verification: Take the ten acceptance scenarios after they have been executed and check the log. PASS when each executed scenario has the four fields. FAIL when any executed scenario lacks one field. Scenarios not yet executed are not a pass.

### NFR-MNT-01 One requirement can change without rewriting unrelated requirements

- Quality: Maintainability
- Statement: A change to a single requirement's text keeps every other requirement id and body unchanged, and adds a dated change note.
- Threshold: The diff of unrelated requirement bodies is empty.
- Verification: Edit one FR's exception text and diff the file. PASS when only that FR and the change note differ. FAIL when another FR body changes in the same edit without its own note.

### NFR-EXT-01 A new invocable specialist does not change intake behavior

- Quality: Extensibility
- Statement: Making one additional specialist invocable does not change the PASS conditions of AC-01 or AC-02.
- Threshold: AC-01 and AC-02 still pass with the same steps after the specialist becomes invocable. How a specialist is registered is not decided here.
- Verification: Repeat AC-01 and AC-02 after the role becomes invocable. PASS when their PASS conditions still hold. FAIL when intake requires the new role or changes its stored fields.

### NFR-SEC-01 Secrets and unauthorized production actions stay out

- Quality: Security
- Statement: Project records contain no secret values (FR-ST-03). No production deploy, data migration, DNS change, billing change, or destructive production operation runs unless a project record quotes a Client authorization for that specific action.
- Threshold: Zero secret values in the project tree. Zero such operations without a quoted authorization. There is no approved spending limit to measure against; that limit is a Client open question.
- P1-03 note: ADR-0009 sets the authorized budget to 0. The sentence above is kept as written. The ADR is the decision. Do not treat the limit as still open.
- Verification: Search project files for private-key headers and for records of those operations. PASS when no secret value is present and every such operation, if one exists, cites the Client authorization. FAIL otherwise.

### NFR-DIN-01 The three control records do not diverge

- Quality: Data integrity
- Statement: Project state, task register, and handoff agree on phase, active task, and next action after each material update (FR-ST-01). A task id cited by the handoff exists in the register.
- Threshold: Zero unresolved disagreements at the end of a work piece.
- Verification: Compare the three fields after AC-05 and after AC-07. PASS when they match and cited ids exist. FAIL when any field differs.

### NFR-CTX-01 Resume reading is a named list

- Quality: Context efficiency
- Statement: The handoff resume list is an explicit list of paths. It does not say to read the whole repository. A token or character budget is **TBD**.
- Evidence needed to set the budget: one resumed session that records the size of the required read set and whether that set fit in the session without dropping the brief or the active task.
- Verification: Read the handoff. PASS when every required item is a path and the active task's contract is included or linked. FAIL when the instruction is to read the repository, or the active task contract is neither listed nor linked.

### NFR-EVD-01 VERIFIED is backed by a record

- Quality: Evidence-based verification
- Statement: A task status of `VERIFIED` has a QA PASS record for that task id (FR-QA-03). A project claim that a behavior works has a command, file inspection, or scenario result cited.
- Threshold: Zero `VERIFIED` tasks without a QA PASS record.
- Verification: List tasks in `VERIFIED` and open each QA record. PASS when each has a PASS and evidence summary. FAIL when the set is non-empty and any item lacks them. An empty set passes this NFR and does not pass the product scenarios.

### NFR-SCN-01 Session resume matches the handoff

- Quality: Session continuity
- Statement: The first statement of a new session, before edits, repeats the handoff's project id, phase, and next action.
- Threshold: Exact match on those three strings, or FR-SC-03 recovery before edits. No extra sessions are required. A multi-day gap test is **TBD** under NFR-REL-01.
- Verification: AC-09.

## Constraints

These restate locked Client Input or organization rules. They are not new decisions.

- Environment is Cursor, using Rules, Agents, Skills, Commands, and other integrations Cursor actually supports.
- No independent AI SaaS platform.
- No separate backend or server unless a later finding shows a Must requirement cannot be met without one. This document does not make that finding.
- No dependency on any other organization's repository or assets.
- No automatic production action without recorded authorization.
- Technical choices inside the brief stay with the Orchestrator (ADR-0004). This baseline does not exercise that authority.
- ADR-0006 remains PROPOSED and is not a requirement.
- Task status vocabulary and project phase vocabulary stay distinct (FR-EX-01).

## Assumptions

Each assumption's original text is unchanged. The disposition line is a P1-03 label, not a new requirement.

- **A-01.** A durable record that a later Cursor session can open is enough to satisfy persistent state until P1-02 shows otherwise. This does not choose a file format or a database.
  - P1-03 disposition: **DEFERRED**. P1-02 did not reopen Cursor and prove it. Owner: Architecture. Consequence: do not claim FR-ST-02 is satisfied by a file format. A restart check remains required before VERIFIED.
- **A-02.** "Independent QA" can be satisfied by a later pass in Cursor. P1-02 has not shown that a second agent can be invoked. If it cannot, FR-QA-01 requires `VERIFIED` to stay unset.
  - P1-03 disposition: **DEFERRED**. P1-02 did invoke quality-director separately, and that pass rejected an unverified claim. That does not execute AC-07. Owner: Quality director when product QA starts. Consequence: `VERIFIED` stays unset without a separate pass and evidence.
- **A-03.** The predecessor status that usually unlocks a dependent task should be chosen in P1-03, not in this baseline. Until then a blank value blocks the dependent task (FR-DEP-02).
  - P1-03 disposition: **DEFERRED**. This exit review did not choose the status. Owner: Architecture, under ADR-0004, unless the choice changes what the Client accepts. Consequence: a blank required status still blocks the dependent task (FR-DEP-02). Q-06 stays TBD.
- **A-04.** This repository has one active product project, `orchestration-engine`. A future second project must be named in the handoff or FR-SC-02 fails.
  - P1-03 disposition: **VERIFIED** for the current tree. The only `CLIENT_BRIEF.md` under `projects/` is this project's. The future-project clause remains a requirement, not a new fact.
- **A-05.** The engine has no human-facing graphical product UI in the current brief. The lifecycle UX stage is not required for Discovery exit unless the brief gains a UI.
  - P1-03 disposition: **VERIFIED** against the current brief. The brief lists no UI capability. Consequence: the UX lifecycle stage stays deferred unless the brief changes.

## Open questions

Not decided here.

- **Q-01.** Which observable outcome will the Client use to accept the engine? Proposed exit criteria are in `DISCOVERY_EXIT_CRITERIA.md` and are not accepted.
  - P1-03: answered by ADR-0007. The question text stays. Product acceptance is not Discovery exit.
- **Q-02.** Is any external service other than Cursor in scope?
  - P1-03: answered by ADR-0008.
- **Q-03.** What spending limit is approved?
  - P1-03: answered by ADR-0009. The limit is 0.
- **Q-04.** Which production actions, if any, will be authorized later?
  - P1-03: answered by ADR-0010. None are authorized. A future grant needs a new PO decision.
- **Q-05.** What finite retry limit should be recorded? **TBD.** Becomes a Client decision only if retries spend money (NFR-REL-02).
- **Q-06.** Which predecessor status should normally unlock a dependent task? **TBD** under A-03. Blank remains blocking.
- **Q-07.** What token or size budget should bound the resume set? **TBD** under NFR-CTX-01.

## Document gaps and contradictions

- Lifecycle stage 3 is Product Definition, which includes acceptance criteria. The project phase remains Discovery because the PO has not accepted exit. These requirements exist during Discovery. They do not move the phase.
- `TASKS.md` gives P1-03 the job of specifying contracts, state, QA, recovery, and resume. P1-01 now specifies the behavior. P1-03 still has to bind that behavior to an operable model after P1-02. P1-03 must not change the brief.
- `organization/operating-model/orchestration.md` names specialist roles that have no invocable agent file (risk R-004). FR-DP-01 forbids assigning those names as if they had run.
- Memory architecture says source and tests are authoritative for implementation. No engine source or tests exist. Until they exist, this baseline is the behavioral specification, and it is not evidence that the behavior runs.
- The P0 audit recommendation (ADR-0006) is not incorporated as a requirement.

## Change history

- 2026-11-28: Initial baseline from P1-01. No requirement is implemented in an engine.
- 2026-11-28: P1-03 added disposition labels for A-01 through A-05, pointers from Q-01 through Q-04 to ADR-0007 through ADR-0010, and a note on NFR-SEC-01. No requirement behavior was rewritten.
