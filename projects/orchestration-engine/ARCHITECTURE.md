# Architecture Baseline

- Project: `orchestration-engine`
- Task: ARCH-01
- Date: 2026-11-28
- Status at ARCH-01: design only. No product scenario has been run.
- Status at ENG-01 increment 1, 2026-11-28: `control/policy.json`, `control/schema/`, and the standard-library `checker/` exist. Intake, planning, dispatch, scheduling, integration, recovery automation, and the product scenarios are not built.

Decisions: ADR-0011 through ADR-0015. ADR-0006 is SUPERSEDED. Its original text remains in `DECISION_LOG.md`.

## 1. Architectural style

The engine is a **local deterministic control plane**.

JSON records are the execution authority. The Cursor Main Agent is the only coordinator. Subagents are workers, used only after a real invocation. A later Python standard-library checker evaluates transition rules with no network, no package, and no server. Markdown files are projections and narrative, not the authority for task status.

This is not a SaaS product and not a backend. One operator, one workspace, and git as history are enough for every Must requirement. A listening server is not required. ADR-0005 still blocks a server unless a later finding shows a Must rule cannot be met locally. No such finding exists.

## 2. Why this and not the alternatives

| Option | Why it lost or won |
|---|---|
| Markdown procedure only (ADR-0006) | Keeps contracts and a QA pass, and loses. Dependencies, retries, and file ownership would be enforced by memory. P1-02 found no Cursor queue. |
| Hosted service or database server | Adds a process ADR-0005 does not allow. No concurrent external client exists. |
| SQLite file | Reviewable only with a tool. JSON diffs are readable in git. |
| YAML as the machine record | Easier to edit and easier to parse two ways. Not selected. |
| JSON control records plus a local checker | Selected in ADR-0011 and ADR-0013. |

`python --version` during ARCH-01 returned `Python 3.15.2`. That supports the checker target. The checker is not written here.

## 3. Components and boundaries

| Component | Owns | Must not |
|---|---|---|
| Policy Gate | Classify an action as local, external, paid, or production | Call a service or deploy |
| Intake Recorder | Store the Client's words and any labeled interpretation | Start tasks for an objective-less request |
| Analysis Recorder | Map scope and mark gaps blocking or deferrable | Invent a business fact |
| Planner | Create tasks at `PENDING` with the contract fields | Set `VERIFIED` or `ACCEPTED` |
| Contract Store | Keep every material contract version | Drop the previous text |
| Dependency Guard | Decide ready versus waiting from records | Assume Cursor orders work |
| Dispatcher | Assign the Main Agent or an allow-listed role; store invocation truth | Mark `invoked` without an invocation id |
| Execution Ledger | Append status transitions and attempts. Failure sets `BLOCKED` | Leave a failed task `IN_PROGRESS` or move it to `PENDING` |
| Integrator | Compare outputs with the contract before `IMPLEMENTED` | Drop a conflicting value |
| QA Gate | Accept a PASS only from a different invocation | Let the authoring pass set `VERIFIED` |
| Acceptance Gate | Record the Client's ACCEPTED decision | Set `ACCEPTED` from an agent |
| Recovery Reader | Compare control records, handoff, and git before further edits | Continue from a stale handoff |
| Projection Writer | Rewrite the handoff summary from the JSON | Become the status authority |
| Control Store | Hold the JSON | Hold secrets |
| Checker | Evaluate the predicates below, when it exists | Use the network or a package |

The Main Agent runs the coordinator components. A subagent may perform the task body inside `allowedPaths` and return an artifact. It does not edit the dependency graph, set `VERIFIED`, or set `ACCEPTED`.

Details and failure boundaries are in `COMPONENT_DESIGN.md`. Records are in `DATA_AND_STATE_MODEL.md`. Cursor limits are in `CURSOR_INTEGRATION_DESIGN.md`.

## 4. Data flow

```text
Client text
  -> Intake Recorder -> control/intakes/*.json
  -> Analysis Recorder -> control/analyses/*.json
  -> Planner -> control/tasks/*.json at PENDING
  -> Dependency Guard reads tasks
  -> Dispatcher writes control/dispatch/*.jsonl
  -> Worker (Main Agent or one invoked subagent) writes artifacts inside allowedPaths
  -> Integrator writes control/reviews/*.json then IMPLEMENTED
  -> QA Gate, separate invocation, writes control/qa/*.json
  -> VERIFIED only on QA PASS; ACCEPTED only from the Client
  -> Projection Writer updates SESSION_HANDOFF.md and the status summary
```

Git remains the history of both JSON and source files. Source and tests remain the authority for whether product code behaves. A control record that says a test passed is not that test.

## 5. Execution flow

1. Policy Gate runs before the action. External integration, spend, and production actions stop.
2. Recovery Reader runs at session start. A mismatch stops the rest of the flow until a recovery record exists.
3. Intake and analysis run. A blocking gap produces no executable task for that part.
4. Planning writes tasks and contracts. Status is `PENDING`.
5. Dependency Guard computes ready and waiting. Default predecessor status is `VERIFIED` (ADR-0012). Blank blocks.
6. Dispatcher assigns only ready tasks whose paths do not overlap an `IN_PROGRESS` task.
7. The worker does the body. The ledger records the attempt.
8. Integrator reviews before `IMPLEMENTED`.
9. A different invocation runs the contracted check. QA Gate writes PASS or FAIL.
10. Projection Writer emits one next action. The work piece is not done while the projection disagrees with the JSON.

No step assumes a slash command, an unverified skill, or a hook.

## 6. Extension

- A new project is a new directory under `projects/<id>/` with its own `control/` and its own `projectId`. The checker rejects a record whose `projectId` is not the active one. Business rules are not copied into `organization/`.
- A new subagent is not on the allow-list until a real invocation id has been stored for a probe. Until then the dispatcher cannot set `invoked` true for that name.
- A skill may be read as advice. It is not a control-plane dependency. Only `session-continuity` and `quality-and-release` have execution evidence, and even those do not replace the checker.
- A hook may be added later as a defense in depth. The design does not require one. The removed P1-02 probe is not a deployed hook.

## 7. Security and autonomy boundary

| Action class | Examples | Gate |
|---|---|---|
| Local and reversible | Edit project files, read git, run a local stdlib check | Orchestrator, inside the brief |
| Research | Public docs, official pages, public GitHub | Allowed by ADR-0008. No account connection |
| External integration | API, plugin, logged-in service | Deny until a new PO approval |
| Spend | Paid model call, paid API | Deny. Budget is 0 (ADR-0009) |
| Production | Deploy, DNS, billing, ownership, access, destructive change | Deny (ADR-0010) |
| Client acceptance | Status `ACCEPTED` | Client only (ADR-0007) |

The Policy Gate is a predicate the checker will enforce. ARCH-01 does not claim it already runs.

Secrets are not fields in the control schema. A private-key header in any control file is an integrity failure. The value is not stored in the failure record; the record says a secret pattern was rejected.

## 8. Quality gates

| Gate | Pass condition | Who may not pass it |
|---|---|---|
| Integration | Review record cites the task and the acceptance comparison | An unread specialist result |
| Verified | QA record has a different invocation id, the contracted method, PASS, and an evidence summary | The authoring pass, including the Main Agent about its own work |
| Accepted | A Client decision record names the task or release | Any agent |
| Release or maintenance that touches production | A PO authorization that names the action | The release-operations role by itself |

`IMPLEMENTED`, `VERIFIED`, and `ACCEPTED` stay three different statuses. Product scenarios AC-01 through AC-10 are not PASS.

## 9. Requirement mapping

| ID | Architectural home |
|---|---|
| FR-IN-01, FR-IN-02, FR-IN-03 | Intake Recorder |
| FR-AN-01, FR-AN-02, FR-AN-03 | Analysis Recorder. Spend, external services, and production stay blocking until the ADR already answers them |
| FR-PL-01, FR-PL-02, FR-PL-03 | Planner |
| FR-TC-01, FR-TC-02, FR-TC-03 | Contract Store and Dispatcher |
| FR-DP-01, FR-DP-02, FR-DP-03, FR-DP-04 | Dispatcher and ADR-0015 |
| FR-DEP-01, FR-DEP-02, FR-DEP-03 | Dependency Guard and ADR-0012 |
| FR-EX-01, FR-EX-02, FR-EX-03 | Execution Ledger |
| FR-INT-01, FR-INT-02, FR-INT-03 | Integrator |
| FR-QA-01, FR-QA-02, FR-QA-03, FR-QA-04 | QA Gate and ADR-0015 |
| FR-RC-01, FR-RC-02, FR-RC-03 | Execution Ledger and ADR-0014 |
| FR-ST-01, FR-ST-02, FR-ST-03 | Control Store, Projection Writer, Recovery Reader |
| FR-SC-01, FR-SC-02, FR-SC-03 | Recovery Reader and Projection Writer |
| NFR-REL-01 | Recovery Reader. One restart is the required check. Longer durability stays TBD |
| NFR-REL-02 | ADR-0014 |
| NFR-REC-01 | Recovery Reader writes the recovery record before other edits |
| NFR-OBS-01 | Ledger, dispatch log, QA record, and recovery record each store date, actor, task id, and outcome |
| NFR-MNT-01 | Requirements stay in `REQUIREMENTS.md`. Control records do not copy requirement bodies |
| NFR-EXT-01 | Allow-list addition does not change Intake Recorder fields |
| NFR-SEC-01 | Policy Gate and secret rejection. Budget text in the NFR is superseded by ADR-0009 for the limit |
| NFR-DIN-01 | Projection Writer plus checker compare phase, active task, and next action |
| NFR-CTX-01 | Handoff lists explicit paths. Token budget stays TBD |
| NFR-EVD-01 | QA Gate |
| NFR-SCN-01 | FR-SC-02 and AC-09, still not executed |

38 functional ids and 11 non-functional ids are in the table.

## 10. Implementation increments

ARCH-01 builds none of these.

| Increment | Builds | Does not build | Check before the next increment |
|---|---|---|---|
| 1 | JSON schema and the stdlib checker for transitions, paths, secrets, and `projectId` | Subagent dispatch, UI, server | Checker tests on fixture JSON, including a rejected secret and a blocked dependency |
| 2 | Intake, analysis, plan, and dependency guard writing real control files for this project | Production actions | AC-01, AC-02, AC-03, and AC-05 can be attempted. They are not PASS now |
| 3 | Dispatch records tied to real Task invocations | A claim that invocation equals completion | AC-04, with `invoked` false when no id exists |
| 4 | QA Gate, recovery drill, projection | Client acceptance by an agent | AC-07, AC-08, AC-09, AC-10. A close/open of Cursor is required for AC-09 |

ENG-01 may start at increment 1 only. It is not started in ARCH-01.

## 11. ARCH-01 design checks

These checks are inspections of this design, not runs of AC-01 through AC-10.

| ID | Evidence in this baseline | Result |
|---|---|---|
| AC-ARCH-01 | Sections 1, 3, and 5 cover every brief capability | PASS |
| AC-ARCH-02 | Section 9 maps all 38 FR and 11 NFR | PASS |
| AC-ARCH-03 | Section 3 separates coordinator and workers | PASS |
| AC-ARCH-04 | `DATA_AND_STATE_MODEL.md` task, contract, and dependency sections | PASS |
| AC-ARCH-05 | `DATA_AND_STATE_MODEL.md` persistence and recovery | PASS |
| AC-ARCH-06 | `DATA_AND_STATE_MODEL.md` memory separation | PASS |
| AC-ARCH-07 | `CURSOR_INTEGRATION_DESIGN.md` puts NOT VERIFIED mechanisms off the critical path | PASS |
| AC-ARCH-08 | Section 7 and ADR-0007 through ADR-0010 | PASS |
| AC-ARCH-09 | Section 8 and ADR-0015 | PASS |
| AC-ARCH-10 | ADR-0006 index status SUPERSEDED; body retained; ADR-0011 | PASS |
| AC-ARCH-11 | ADR-0011 through ADR-0015 | PASS |
| AC-ARCH-12 | Section 10 | PASS |
| AC-ARCH-13 | No conflict with ADR-0005, ADR-0007, ADR-0008, ADR-0009, ADR-0010 | PASS |
| AC-ARCH-14 | Section 7 denies spend, external integration, and production | PASS |

Inspection of a design document is not verification of the engine. An independent quality-director pass, invocation `0eb72a50-c723-4eb3-90e4-6c87dd9c43a4`, first returned REJECT for AC-ARCH-04. After the failure status and `contractVersions` name were aligned, the retest token `P-ARCH-QA-RETEST` returned AC-ARCH-04 PASS and design baseline ACCEPT. Product scenarios AC-01 through AC-10 remain not PASS.
