# Cursor Integration Design

- Project: `orchestration-engine`
- Task: ARCH-01
- Date: 2026-11-28
- Source of evidence: `CURSOR_CAPABILITY_AUDIT.md`. Nothing below promotes NOT VERIFIED to PASS.

The control plane does not require a slash command, an unverified skill, or a hook. Subagents are optional workers. The Main Agent can complete a local attempt with `invoked: false` and still cannot set `VERIFIED` alone.

## Mechanisms

| Mechanism | Verified | Not verified | Allowed role | Fallback if it does not run |
|---|---|---|---|---|
| Rules (`alwaysApply` on the four project rules) | PASS. Distinctive sentences were quoted without opening the files. The status enum appeared in five new subagents. | No conflict test beyond the vocabulary note already recorded | Always-on constraints for the Main Agent and subagents | None required for the control plane. If a future session does not receive the rules, Recovery Reader still uses the JSON and the ADRs on disk |
| Subagents, five project roles | PASS. Each returned a token and an agent id | A subagent that starts and then hangs or crashes was not observed. An invalid resume id failed before start | Workers for a bounded task body. `quality-director` is the preferred separate QA invocation | `invoked: false`, Main Agent does the body, `VERIFIED` stays unset until some other invocation id exists |
| Skill `session-continuity` | PASS as a resume behavior in P1-02 | Not a parser of JSON control records | Advice to read the handoff first | Recovery Reader is the control-plane resume. It does not call `/org-resume` |
| Skill `quality-and-release` | PASS as evidence discipline in P1-02 | It did not execute AC-01 through AC-10 | Reminder of gates | QA Gate records. The skill text is not the evidence |
| Skills `implementation`, `product-discovery`, `product-specification`, `software-architecture`, `ux-ui-design` | Discovered in the catalog | Execution NOT VERIFIED | Not on the critical path. A later proof may allow their use as advice | Do not wait for them. Do not treat a read of the file as activation |
| Commands `org-resume`, `org-status`, `org-plan` | Files exist | UI recognition and invocation NOT VERIFIED | None | Recovery Reader, Projection Writer, and `PROJECT_STATE.md` |
| Hook `beforeShellExecution` | One temporary probe logged `FIRED ... len=941`, then the files were deleted | Not a permanent hook. Other events NOT VERIFIED | None in the critical path | Policy Gate and the checker. A future hook is optional defense in depth and needs a new probe before any increment depends on it |

## Integration rules

1. Dispatcher writes `invocationId` only from the runtime response. A missing id is null and `invoked` is false.
2. Success of the Task tool is not task completion. Completion is the Integrator review, then the QA Gate.
3. File ownership is `allowedPaths` in the contract plus the Dependency Guard intersection check. Cursor is not treated as enforcing it.
4. Retry count lives in `attempts`. Cursor is not treated as retrying.
5. Session survival is the `control/` files in git, plus a future restart test. Cursor chat memory is not the store.
6. If a design note wants an unverified mechanism, that note is an assumption and the increment that needs it cannot start until a new check records PASS. This baseline has no such note on the critical path.

## What remains unproven

- Restart after Cursor closes (A-01, AC-09).
- Checker behavior, because the program does not exist.
- A started subagent failing after it has begun.
- Any slash command and any hook left in the repository.

Those are verification tasks for later increments, not reasons to add a server or a paid service.
