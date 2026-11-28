# Project State

- Project ID: `orchestration-engine`
- Current lifecycle phase: Development. ENG-01 increments 1 through 4 are verified. ORG-UI-01 console is verified for this increment only.
- Last updated: 2026-11-28 (ORG-UI-01)
- Last verified commit: `d49bcaafc5145f57dee8837766b187cdbaeb39a1` (organization foundation only; this project record is not in that commit)
- Overall status: Increments 1 through 4 are VERIFIED. The Organization Console increment ORG-UI-01 is VERIFIED. The engine is not accepted.

## Verified summary

The checker, store, transition engine, intake, analysis, planner, and dispatcher exist. The dispatcher records an invocation id the orchestrator supplies. It does not call a subagent. Independent QA accepted increments 1 through 4. AC-01 through AC-10 are not run. A scheduler, worker loop, integrator, QA orchestration, acceptance, and recovery automation are not built.

The Organization Console is a separate read-only application at the repository root, `console/`. ADR-0016. It reads this repository. It does not change orchestration behavior.

## Implemented

- Organization repository foundation, requirements, discovery, and ARCH-01 design baseline.
- ENG-01 increments 1 through 4.
- ORG-UI-01: `console/` local UI and read-only API. Startup from the repository root: `python -m console` on `127.0.0.1:8765`.

## Verified

- Foundation commit `d49bcaafc5145f57dee8837766b187cdbaeb39a1` was verified in TASK P0-02.
- ARCH-01 design was accepted by QA retest token `P-ARCH-QA-RETEST`.
- ENG-01 increment 1: QA token `ENG-01-I1-QA-RETEST` ACCEPT.
- ENG-01 increment 2: QA token `ENG-01-I2-QA-RETEST` ACCEPT.
- ENG-01 increment 3: QA token `ENG-01-I3-QA` ACCEPT.
- ENG-01 increment 4: Python 3.15.2, `python -m unittest discover -s tests -v` returned 54 tests, OK. Read-only probe `010f8f90-75f2-4bf0-ba6c-b14af906a29c`. QA invocation `4906f6ff-5cbe-4dc9-b00a-d72fa76e755d` token `ENG-01-I4-QA` ACCEPT. QA did not observe that Cursor call itself.
- ORG-UI-01: QA invocation `694d05d9-a971-46b7-b302-6e61ee3c4ed1`, token `ORG-UI-01-QA`, ACCEPT. Not Client ACCEPTED.

## Accepted

PO decisions ADR-0001 through ADR-0005 and ADR-0007 through ADR-0010. Architecture decisions ADR-0011 through ADR-0015. ADR-0016 accepts the console architecture. ADR-0006 is SUPERSEDED by ADR-0011. Increments 1 through 4 and the console are not Client ACCEPTED.

## Active tasks

- ORG-UI-01 is verified for the console increment. It is not Client ACCEPTED.

## Blocked tasks

- Product acceptance under ADR-0007. AC-01 through AC-10 have not run.

## Risks

See `RISKS_AND_ISSUES.md`. R-014 is mitigated by the roadmap. R-015, R-016, and R-017 are open. R-013 remains open because restart recovery is untested.

## Decisions requiring attention

- Do not implement the ADR-0006 Markdown-only loop.
- Product acceptance is ADR-0007 and is not met.
- ADR-0016: the console is read-only, loopback, and organization-scoped. Do not add mutation endpoints inside this version.
- The dispatch jsonl schema was not extended.

## Latest verification evidence

- 2026-11-28, ORG-UI-01: from `console/`, `python -m unittest discover -s tests -v` returned `Ran 6 tests in 3.312s` and `OK`. QA reran `Ran 6 tests in 3.393s` and `OK`. Browser inspection of `http://127.0.0.1:8765/` showed 1 project, 5 configured agents, runtime Unknown, 0 structured tasks, and 0 dispatch packets. QA token `ORG-UI-01-QA` ACCEPT. No commit.
- 2026-11-28, ENG-01 increment 4: Python 3.15.2. `python -m unittest discover -s tests -v` returned `Ran 54 tests` and `OK`. Probe token `ENG-01-I4-PROBE`. QA token `ENG-01-I4-QA` ACCEPT. No commit.

## Next actions (ordered)

1. Do not start a scheduler, worker loop, integrator, acceptance workflow, or recovery automation.
2. Do not mark product AC-01 through AC-10 PASS.
3. Commit only when the Client asks.
