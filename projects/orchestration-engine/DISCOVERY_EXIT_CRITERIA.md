# Discovery Exit Criteria

- Project: `orchestration-engine`
- Task: P1-01
- Date: 2026-11-28
- Status of this proposal: **PROPOSED**. It was not copied into an ADR.
- Discovery status: P1-03 review on 2026-11-28 concluded **READY FOR ARCHITECTURE**. See `DISCOVERY_CONSOLIDATION.md`. Architecture work has not started. Product acceptance under ADR-0007 has not been met. AC-01 through AC-10 remain Not run.

The PO asked what observable conditions would allow Discovery to end and Architecture & Design to start. The lists below are that proposal. The Client has not accepted them.

## Exit criteria

Discovery may be proposed for closure only when every mandatory condition below is true and the proposal is accepted by the Client, or the Client records a different exit rule.

Architecture & Design starting is not implementation. ENG-01 stays blocked until a later specification task accepts an operable model and ADR-0006 is accepted, revised, or rejected.

## Mandatory conditions

These are required before a phase change out of Discovery.

- **M-01.** `REQUIREMENTS.md` contains a functional requirement for every brief capability, each with an id, actor, success condition, exception, and a check that can PASS or FAIL.
- **M-02.** `ACCEPTANCE_CRITERIA.md` contains the ten PO scenarios, each with Given, When, Then, evidence, PASS, and FAIL.
- **M-03.** P1-02 has a written result that marks each of Rules, Agents, Skills, Commands, and Hooks as IMPLEMENTED, VERIFIED, NOT VERIFIED, or MISSING, based on a check that was actually run. Catalog presence alone does not satisfy VERIFIED.
- **M-04.** Every assumption A-01 through A-05 in `REQUIREMENTS.md` is marked verified, rejected, or explicitly deferred with an owner and a consequence.
- **M-05.** Open questions Q-01 through Q-04 are either answered by the Client or recorded as deferred with the effect that production, spending, and extra services remain unauthorized.
- **M-06.** Document contradictions listed in `REQUIREMENTS.md` are either resolved or carried forward as named open items. None is left implicit.
- **M-07.** Project state, task register, and handoff agree that the phase is still Discovery until the Client accepts exit. A draft of these criteria is not agreement to exit.

Current observation on 2026-11-28, after P1-03:

- M-01 and M-02: PASS as documents. Scenario execution is not PASS.
- M-03: PASS. `CURSOR_CAPABILITY_AUDIT.md` keeps NOT VERIFIED rows.
- M-04: PASS. A-01 and A-02 and A-03 are DEFERRED with owners. A-04 and A-05 are VERIFIED for the current brief and tree.
- M-05: PASS. ADR-0007 through ADR-0010 answer Q-01 through Q-04.
- M-06: PASS. Remaining mismatches are named in `DISCOVERY_CONSOLIDATION.md` and do not change the goal.
- M-07: PASS. State, tasks, and handoff agree that architecture may start and has not started.
- The full PASS / DEFERRED table is in `DISCOVERY_CONSOLIDATION.md` section 7.

## Deferred conditions

These may stay open when Architecture & Design starts.

- **D-01.** Numeric retry limit (Q-05, NFR-REL-02), until a retry would spend money. Until a number exists, FR-RC-02 refuses retries.
- **D-02.** Resume-set size budget (Q-07, NFR-CTX-01), until one resumed session measures the required read set.
- **D-03.** Durability beyond one Cursor close/open, including crash-during-write (NFR-REL-01).
- **D-04.** Usual predecessor status for dependencies (Q-06, A-03). Blank stays blocking, so Architecture can proceed without picking the default.
- **D-05.** CI or an automated harness (risk R-006). Manual evidence recorded in the work log is enough to enter Architecture. It is not enough to mark engine behavior VERIFIED.
- **D-06.** A human-facing UI and the lifecycle UX stage (A-05), unless the brief gains a UI.
- **D-07.** Committing the project documents (risk R-005). Architecture can be written while they are untracked. Loss of the working tree remains a risk. This task still does not create a commit.

## Remaining risks that may be carried into Architecture

Acceptable to carry only if the mandatory conditions are met. They are not acceptable as a reason to skip M-03.

- **R-001.** No engine implementation. Expected at the start of Architecture.
- **R-002.** Dispatch, commands, and hooks lack execution evidence. Acceptable after M-03 records the gap. Not acceptable before M-03.
- **R-003.** ADR-0006 is PROPOSED. Acceptable during Architecture, because that phase is where it must be accepted, revised, or rejected. Not acceptable as an input to ENG-01.
- **R-004.** Some documented roles are not invocable. Acceptable if Architecture obeys FR-DP-01 and does not treat those names as running agents.
- **R-006.** No test harness. Acceptable for Architecture under D-05. Not acceptable for calling a scenario VERIFIED.
- **R-008.** The requirements baseline has not been executed. Expected until an engine exists. Scenarios stay "Not run".

## PO decisions required

This document does not answer these.

- **P-01.** Accept, edit, or reject these exit criteria. Until that happens, Discovery stays open even if every mandatory condition later becomes true.
- **P-02.** Answer Q-01: the Client-visible outcome that means the engine is good enough, if it is different from M-01 through M-07.
- **P-03.** Answer Q-02: any external service besides Cursor. Default while unanswered: none.
- **P-04.** Answer Q-03: spending limit. Default while unanswered: no paid action.
- **P-05.** Answer Q-04: any later production authorization. Default while unanswered: no production action.

Not asked of the PO now:

- Retry count, dependency predecessor status, and context budget stay **TBD** under D-01, D-04, and D-02.
- A backend or server is not requested. It would be escalated only if a later finding shows a Must requirement cannot be met inside the current constraint.

## What this proposal does not do

- It does not set the project phase to a later lifecycle stage.
- It does not accept ADR-0006.
- It does not mark P1-01, P1-02, or any acceptance scenario VERIFIED.
- It does not authorize implementation.
