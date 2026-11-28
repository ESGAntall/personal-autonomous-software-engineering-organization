# Discovery Consolidation

- Project: `orchestration-engine`
- Task: P1-03
- Date: 2026-11-28
- This review does not design an architecture, choose a technology, or run acceptance scenarios.

## 1. Executive Summary

P0-03 created the project record. P1-01 specified 38 functional requirements, 11 non-functional requirements, and 10 acceptance scenarios. P1-02 executed Cursor checks and kept NOT VERIFIED results as NOT VERIFIED. The PO has now answered Q-01 through Q-04 in ADR-0007 through ADR-0010.

The requirements are clear enough to design from. No open contradiction changes the product goal. Cursor limits that were not proven can be designed around by not depending on them. Product acceptance is a later bar: AC-01 through AC-10 are still not run.

**Discovery verdict: READY FOR ARCHITECTURE.**

Architecture work has not started. ADR-0006 stays PROPOSED. The engine is not implemented and is not VERIFIED.

## 2. Product Scope Confirmation

The Client Brief is unchanged. In-scope capabilities remain intake, analysis, planning, task contracts, dispatch, dependencies, tracking, integration, independent QA, failure recovery, persistent state, and session continuity.

Out of scope, now with the new decisions applied:

- No independent AI SaaS.
- No separate backend unless a later finding shows a Must requirement cannot be met. No such finding exists.
- No dependency on another organization's repository.
- No external service integration (ADR-0008). Public Internet, official docs, and public GitHub research remain allowed.
- No paid call and no action that can incur cost (ADR-0009).
- No production deploy, DNS, billing, ownership, production access change, or destructive or hard-to-reverse data action (ADR-0010).

Q-01 (ADR-0007) is the product acceptance bar. It is not the bar for leaving Discovery.

## 3. P1-01 Requirements Review

Counts checked against the documents: **38** functional requirements in the trace table and headings, **11** non-functional requirements, **10** acceptance scenarios. The execution table in `ACCEPTANCE_CRITERIA.md` still says Not run for every scenario. This review does not change that.

| Check | Result |
|---|---|
| Every functional requirement traces to the brief, an organization rule, or a P1-01 scenario | Yes. The trace table has 38 sources. Organization-rule rows are constraints, not new product scope. |
| Duplicate or contradictory requirements that change the goal | No goal-changing contradiction. Session resume is specified as FR-SC, NFR-SCN-01, and AC-09 on purpose: behavior, quality, and scenario. |
| Acceptance scenario that cannot be tested | No. Each scenario has Given, When, Then, evidence, PASS, and FAIL. AC-08 is testable both with a recorded limit and with no limit. |
| NFR verification is specific | Yes. Each NFR names a check. Words such as "fast" are not used as criteria. |
| TBD values | Retry count (Q-05, NFR-REL-02), resume-set size (Q-07, NFR-CTX-01), and durability beyond one Cursor restart (NFR-REL-01, D-03) stay TBD, with the evidence needed to set them. |

Issues found, without rewriting requirement behavior:

- **I-01.** `CLIENT_BRIEF.md` still lists Q-01 through Q-04 as open questions. That file is original Client Input and was not edited. ADR-0007 through ADR-0010 answer them. Readers must use the decision log for the decision.
- **I-02.** NFR-SEC-01 still contains the sentence that the spending limit is an open question. A P1-03 note points to ADR-0009. The limit is 0. The check for secrets and unauthorized operations is unchanged.
- **I-03.** `REQUIREMENTS.md` said P1-03 would choose the predecessor status (A-03). This P1-03 is an exit review, not that choice. The status stays unset. FR-DEP-02 still blocks a dependent task while the field is blank.

None of I-01, I-02, or I-03 changes the product goal.

## 4. P1-02 Capability Review

Results are copied from `CURSOR_CAPABILITY_AUDIT.md`. None was upgraded.

| Area | Recorded result | Blocks Discovery? | Can Architecture handle it? | More proof before implementation relies on it? | PO decision needed? |
|---|---|---|---|---|---|
| Rules | 4 PASS | No | Already usable | No, for the behavior already observed | No |
| Subagents | 5 PASS | No | Parent-driven dispatch can be designed from this evidence | A started-then-failed agent is still NOT VERIFIED | No |
| Skills | 2 PASS, 5 NOT VERIFIED | No | Do not require the five unverified skills | Yes, before a design depends on one of those five | No |
| Commands | 3 NOT VERIFIED | No | Do not require `/org-resume`, `/org-status`, or `/org-plan` | Yes, before a design depends on them | No |
| Hooks | `beforeShellExecution` PASS, then removed. Other events NOT VERIFIED | No | Do not require an untested hook | Yes, before a design depends on another event | No |
| Agent starts, then fails | NOT VERIFIED | No | The design must define how failure is detected, because Cursor did not prove it | Yes, before implementation claims the platform detects it | No |
| Dependency queue | No evidence of a Cursor queue | No | Ordering has to be specified by the design. Do not assume Cursor orders work | Yes, before implementation claims a platform queue | No |
| Persistent state across a new session | NOT VERIFIED | No | The design must say how state is kept and how a restart will be checked | Yes, before FR-ST-02 is marked VERIFIED | No |

## 5. PO Decisions Q-01 to Q-04

| Question | ADR | Decision |
|---|---|---|
| Q-01 Engine acceptance | ADR-0007 ACCEPTED | AC-01 through AC-10 must PASS before Client acceptance is proposed. NFRs must be verified. No serious open defect in Security, Data Integrity, or Recoverability. Independent QA evidence is required. IMPLEMENTED, VERIFIED, and ACCEPTED stay distinct. The Client makes the final ACCEPTED decision. This is not Discovery exit. |
| Q-02 External services | ADR-0008 ACCEPTED | No external integration yet. Public research is allowed. An account, API, plugin, or other external service needs a separate PO approval. |
| Q-03 Spending | ADR-0009 ACCEPTED | Authorized budget is 0. No paid service. No action that can incur cost. |
| Q-04 Production | ADR-0010 ACCEPTED | No production deploy, DNS, billing, ownership, production access change, or destructive or hard-to-reverse action. A future grant needs its own PO decision. |

ADR-0001 through ADR-0005 were not rewritten. ADR-0006 stays PROPOSED.

## 6. Assumptions & Open Questions

| ID | Disposition | Owner | Consequence |
|---|---|---|---|
| A-01 Durable record survives a later session | DEFERRED | Architecture | Do not treat a chosen record as proof of FR-ST-02. |
| A-02 A later Cursor pass can be independent QA | DEFERRED | Quality director at product QA | One separate quality-director probe is not AC-07. `VERIFIED` stays unset without a separate evidenced pass. |
| A-03 Predecessor status | DEFERRED | Architecture, unless it changes Client acceptance | Blank status still blocks the dependent task. Q-06 stays TBD. |
| A-04 One active project | VERIFIED for the current tree | — | The only project brief is `projects/orchestration-engine/CLIENT_BRIEF.md`. A second project must be named in the handoff. |
| A-05 No product UI in the brief | VERIFIED against the current brief | — | UX stage stays deferred unless the brief gains a UI. |
| Q-05 Retry limit | DEFERRED, TBD | Architecture, and the PO if a retry would cost money | FR-RC-02 refuses retries while no finite limit is recorded. ADR-0009 forbids a retry that spends money. |
| Q-06 Predecessor status | DEFERRED, same as A-03 | Architecture | Same as A-03. |
| Q-07 Resume-set size | DEFERRED, TBD | Architecture, after one measured resume | NFR-CTX-01 still requires a named path list. The token budget stays unset. |

## 7. Discovery Exit Criteria Assessment

The original exit proposal was not turned into an ADR. This table is the P1-03 assessment of that proposal.

| ID | Content | Evidence | Status | If unfinished |
|---|---|---|---|---|
| M-01 | A functional requirement for every brief capability, with id, actor, success, exception, and a PASS/FAIL check | `REQUIREMENTS.md` trace table and 38 requirement sections | PASS | Would block design. It does not. |
| M-02 | Ten scenarios with Given, When, Then, evidence, PASS, and FAIL | `ACCEPTANCE_CRITERIA.md` AC-01 through AC-10. Execution table: Not run | PASS for the criteria existing. Not a scenario PASS | Missing scenarios would block design. Missing execution blocks product acceptance, not design. |
| M-03 | P1-02 written result from real checks | `CURSOR_CAPABILITY_AUDIT.md` | PASS | Would block design. It does not. NOT VERIFIED rows remain NOT VERIFIED. |
| M-04 | A-01 through A-05 verified, rejected, or deferred with owner and consequence | Section 6 of this file and the disposition lines in `REQUIREMENTS.md` | PASS | An unmarked assumption would let design treat a guess as fact. They are now marked. |
| M-05 | Q-01 through Q-04 answered or deferred with unauthorized effect | ADR-0007 through ADR-0010 | PASS | Would leave authority unclear. They are answered. |
| M-06 | Listed document contradictions resolved or carried as named items | I-01 through I-03, R-004, R-010, ADR-0006 still PROPOSED | PASS | A hidden contradiction could change the goal. The known ones are named and do not change it. |
| M-07 | State, tasks, and handoff agree | Updated together with this review. Phase label stays Discovery until architecture work opens. Exit verdict is READY. No architecture is written here. | PASS | Disagreeing control files would make the next session resume the wrong phase. |
| D-01 | Numeric retry limit | Q-05, ADR-0009 | DEFERRED | Does not block design. Retries stay refused. |
| D-02 | Resume-set size budget | Q-07 | DEFERRED | Does not block design. The resume list must still be explicit paths. |
| D-03 | Durability beyond one restart | NFR-REL-01 | DEFERRED | Does not block design. It blocks claiming that durability is verified. |
| D-04 | Usual predecessor status | A-03, Q-06 | DEFERRED | Does not block design. Blank stays blocking. |
| D-05 | CI or harness | R-006 | DEFERRED | Does not block design. It blocks calling engine behavior VERIFIED from an automated suite that does not exist. |
| D-06 | Product UI and UX stage | A-05 | DEFERRED | Does not block design unless the brief gains a UI. |
| D-07 | Commit the project documents | R-005. This task does not commit. | DEFERRED | Does not block design. Loss of the working tree remains possible. |
| P-01 | PO accepts the exit-criteria text itself | The PO ordered this review and separated product acceptance from Discovery exit. The proposal was not copied into an ADR. | PASS as authority to review. The proposal text is not an ACCEPTED ADR. | A further ballot is not required to start architecture. |
| P-02 | Q-01 | ADR-0007 | PASS | Answered. It does not close product acceptance. |
| P-03 | Q-02 | ADR-0008 | PASS | Answered. |
| P-04 | Q-03 | ADR-0009 | PASS | Answered. |
| P-05 | Q-04 | ADR-0010 | PASS | Answered. |

Distinctions:

- Discovery is complete enough to leave for Architecture & Design.
- Product acceptance is not complete. ADR-0007 has not been met.
- Implementation is not allowed yet. ENG-01 stays blocked.
- Limitations in section 8 may be carried into Architecture.

## 8. Accepted Limitations

These may enter Architecture. They must not be redesigned as if the missing proof already existed.

- Five skills, three slash commands, and hook events other than the removed `beforeShellExecution` probe are NOT VERIFIED.
- No proof that a started subagent later fails visibly.
- No proof of a Cursor dependency queue.
- No proof that execution state survives closing Cursor.
- No engine, no scenario PASS, no CI.
- ADR-0006 is not an accepted design.
- Project files are uncommitted.
- Retry limit, predecessor status, and resume-set size are TBD under the consequences in section 6.

## 9. Remaining Blockers

**Blockers for Architecture:** none.

**Blockers for implementation and for Client acceptance,** which do not block Architecture:

| Blocker | Why it blocks | Resolution |
|---|---|---|
| ADR-0006 still PROPOSED | Implementation must not start from an unaccepted recommendation | Architecture accepts, revises, or rejects it before ENG-01 |
| AC-01 through AC-10 not run | ADR-0007 | Run them after an engine exists. Do not mark them PASS now |
| NFRs not verified, and no independent QA evidence for the product | ADR-0007 | A separate QA pass with recorded evidence |
| Serious Security, Data Integrity, or Recoverability defects unknown because the product does not exist | ADR-0007 | Test those NFRs before acceptance. None is an open production incident today |
| NOT VERIFIED Cursor mechanisms | A design that depends on them would be false | Architecture avoids them or schedules a new check before implementation uses them |
| A-01 and session restart | FR-ST-02 is not verified | Include a restart check in the later verification plan |
| Budget remains 0 | ADR-0009 | Do not add a paid dependency without a new PO decision |

## 10. Final Verdict

**READY FOR ARCHITECTURE**

The brief and the requirements do not contain an unresolved contradiction that changes the goal. The requirements and scenarios are specific enough to design from. P1-02 was executed and recorded. Q-01 through Q-04 are PO decisions. Assumptions are verified or deferred with an owner and a consequence. No business or authority question remains that blocks a design inside the brief.

NOT VERIFIED Cursor features are not treated as a reason to stay in Discovery, because a design can refuse to depend on them.

## 11. Recommended Next Phase

**Architecture & Design.** Not implementation.

The next phase should:

- Stay inside the brief and ADR-0005, ADR-0008, ADR-0009, and ADR-0010.
- Treat NOT VERIFIED commands, skills, and hook events as unavailable.
- Dispose of ADR-0006 by accepting, revising, or rejecting it.
- Leave predecessor status blank-blocking until a recorded choice exists.
- Not write engine code in order to finish the design.
- Not mark AC-01 through AC-10 PASS.

This file does not start that phase.
