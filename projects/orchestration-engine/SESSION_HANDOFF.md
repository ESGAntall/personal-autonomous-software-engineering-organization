# Session Handoff

> A fresh Cursor session resumes from this page, then checks git against the statements below.

- Updated: 2026-11-28 (ORG-UI-01 verified)
- Active project: `projects/orchestration-engine/`
- Current phase: ENG-01 increments 1 through 4 are VERIFIED. ORG-UI-01 is VERIFIED for the console only. The engine is not Client ACCEPTED.
- Current branch / commit: `main` at `d49bcaafc5145f57dee8837766b187cdbaeb39a1`
- Working tree status: `projects/orchestration-engine/` and `console/` are untracked. No commit was created.

## What was completed (verified only)

- TASK P0-02 repository foundation. Evidence: commit `d49bcaafc5145f57dee8837766b187cdbaeb39a1`.
- ARCH-01 design. Evidence: QA retest token `P-ARCH-QA-RETEST`.
- ENG-01 increments 1 through 4. Evidence is in `WORK_LOG.md`. Increment 4 QA token `ENG-01-I4-QA`.
- ORG-UI-01 Organization Console. Evidence: QA invocation `694d05d9-a971-46b7-b302-6e61ee3c4ed1`, token `ORG-UI-01-QA`, ACCEPT. Console tests `Ran 6 tests` `OK`. Not Client ACCEPTED.

## What is currently in progress

- ORG-UI-01 is verified for the console. Product scenarios AC-01 through AC-10 are not run.

## Exact next action

The next increment has not been assigned. Do not build a scheduler, worker loop, integrator, acceptance workflow, or recovery automation from this handoff. Do not commit unless the Client asks.

## How to start the console

From the repository root:

`python -m console`

Open `http://127.0.0.1:8765/`. The server binds to loopback port 8765 and does not modify records.

## Relevant files / entry points

- `console/main.py`
- `console/server.py`
- `console/data/model.py`
- `console/static/index.html`
- `console/tests/test_console.py`
- `projects/orchestration-engine/DECISION_LOG.md` ADR-0016

## Commands already run and results

From `console/` on the same machine that served the UI:

- `python -m unittest discover -s tests -v` — `Ran 6 tests in 3.312s`, `OK`. QA later recorded `Ran 6 tests in 3.393s`, `OK`.

From `projects/orchestration-engine` on Python 3.15.2, unchanged by this UI task:

- `python -m unittest discover -s tests -v` — 54 tests, OK, from increment 4. The engine suite was not re-run for ORG-UI-01 because engine code was not changed.

## Blockers / required access

- ADR-0007 blocks Client acceptance.
- Restart recovery is still untested (R-013).
- Completion does not scan git unless the caller passes the changed paths (R-015).
- The console has no authentication (R-016) and must stay on `127.0.0.1`.

## Important decisions / constraints

- ADR-0016: repository-root `console/`, stdlib Python, vanilla HTML/CSS/JS, loopback only, read-only, no fabricated runtime status.
- Python still does not call a subagent.
- `ARCHITECTURE.md` section 10 was not rewritten.
- AC-01 through AC-10 are not PASS.

## Read next

1. `SESSION_HANDOFF.md`
2. `PROJECT_STATE.md`
3. `console/server.py`
4. `IMPLEMENTATION_ROADMAP.md`
5. `TASKS.md`
