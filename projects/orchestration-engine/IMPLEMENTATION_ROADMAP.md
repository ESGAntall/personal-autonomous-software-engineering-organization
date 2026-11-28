# Implementation Roadmap

- Project: `orchestration-engine`
- Date: 2026-11-28
- This file records implementation order. It does not replace `ARCHITECTURE.md`, `COMPONENT_DESIGN.md`, or ADR-0011 through ADR-0015.

## 1. What stayed the same

The approved architecture is a local control plane. JSON under `control/` is the execution record. The Main Agent is the coordinator. Workers are the five allow-listed roles. `VERIFIED` requires a separate QA invocation. `ACCEPTED` belongs to the Client. The predecessor default is `VERIFIED`. Local attempts are capped at 3. Paid, external, and production actions stay denied.

`ARCHITECTURE.md` section 10 is the original increment sketch from ARCH-01. That section was not edited. This roadmap does not delete it and does not treat the sketch as a rejected architecture.

## 2. Why the order differs

The PO authorized the implementation increments in this order:

1. Schema and checker, so records could be validated before anything wrote them.
2. Control store and state transitions, so later writers would not hand-edit JSON.
3. Intake, analysis, and planning, which write through that store.
4. Dispatch tracking. The orchestrator supplies a real Cursor invocation id. The dispatcher does not call a subagent itself.

Section 10 had grouped intake, analysis, and planning into its second increment, and the store was not a separate row. Building the store first is a sequencing change. It does not change the component responsibilities or the accepted ADRs. No new ADR is required for this file.

## 3. Actual increments

| Actual increment | What was built | Architecture components covered | What remains unbuilt |
|---|---|---|---|
| 1 | `control/schema/`, `control/policy.json`, `checker/` | Checker predicates for project id, task status, dependencies, attempts, dispatch evidence, contract versions, and secrets | No writers |
| 2 | `store/` control store and transition engine | Control Store, Execution Ledger transitions, Contract Store append path, Dependency Guard at start time | No intake, plan, dispatch, or recovery |
| 3 | `planning/` | Intake Recorder, Analysis Recorder, Planner, first contract version written through the store, plan-time dependency graph | No dispatcher or execution |
| 4 | `dispatcher/` | Dispatcher prepare, invocation evidence, completion and failure, post-check of owned paths | No scheduler, worker loop, integrator, QA orchestration, or recovery |

Section 10's increment 2 text is the source of R-014. The actual increment 2 is the store. The actual increment 3 is intake, analysis, and planning. The actual increment 4 is dispatch tracking. Section 10's increment 3 text, which names dispatch tied to real invocations, is the closest architecture row. The code records an id the orchestrator received. It does not invoke Cursor by itself.

## 4. Component map

| Component | Where it stands after increment 4 |
|---|---|
| Policy Gate | Denied action classes are refused before a plan is written. A full ledger line for every deny is not a separate component yet. |
| Intake Recorder | `planning.PlanningService.receive_request` writes `control/intakes/<request-id>.json`. |
| Analysis Recorder | `record_analysis` writes `control/analyses/<analysis-id>.json`. |
| Planner | `create_plan` validates the graph and writes `control/plans/<plan-id>.json`. |
| Contract Store | The task schema is unchanged. The first `contractVersions` entry is written by `ControlStore.create_task`. Plan id, input, expected output, risk, and dependency reasons live on the plan contract because those names are not task-schema fields. |
| Dependency Guard | Start-time predecessor checks remain in the checker. Cycle, self-dependency, and missing-id checks for a new plan are in `planning/graph.py`. There is no queue. |
| Execution Ledger | Increment 2. Planning does not call the transition engine. |
| Dispatcher | `dispatcher.Dispatcher` prepares a packet, appends the approved jsonl invocation line, and then uses the transition engine. Cursor is not claimed to enforce owned paths. |
| Scheduler, worker execution loop, integrator, QA orchestration, acceptance workflow, recovery, projection | Not implemented. |

## 5. Traceability without a schema change

A task record still uses the approved fields. `intakeId` stores the request id. The plan record stores `planId`, `requestId`, `analysisId`, and `taskIds`. That is enough to walk from a task to a request and from a plan to its tasks. Adding `planId` to the task schema was not required, so no ADR was proposed.

## 6. Not implemented

Agent Dispatcher, subagent invocation, execution scheduler, dependency queue, worker execution, result integrator, independent QA orchestration, Client acceptance workflow, recovery automation, session bootstrap, slash commands, hooks, UI, and a server.

A stored plan does not mean a task has run. New tasks are `PENDING`.

ORG-UI-01 added a separate read-only Organization Console at the repository root, `console/`. ADR-0016 records that decision. It is not an orchestration-engine server, it does not mutate control records, and it does not add a scheduler or a worker loop. `python -m console` from the repository root binds `127.0.0.1:8765`.
