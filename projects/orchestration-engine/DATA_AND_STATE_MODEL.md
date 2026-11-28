# Data and State Model

- Project: `orchestration-engine`
- Task: ARCH-01
- Date: 2026-11-28
- ARCH-01 did not create `control/`. ENG-01 increment 1, 2026-11-28, created `control/policy.json` and `control/schema/`. The live tree has no task, dispatch, or QA records.

## 1. Task model

Task status is one of `PENDING`, `IN_PROGRESS`, `BLOCKED`, `IMPLEMENTED`, `VERIFIED`, `ACCEPTED`. Project phase words are not task statuses.

A task record contains:

| Field | Rule |
|---|---|
| `projectId` | Must equal the active project |
| `taskId` | Unique inside the project |
| `intakeId` | Source request |
| `objective`, `scope`, `exclusions` | Exclusions may be `none` |
| `owner` | `main-agent` or an allow-listed role |
| `dependsOn` | `[]` or existing task ids |
| `requiredPredecessorStatus` | Absent means block. Default when planning writes it: `VERIFIED`. `IMPLEMENTED` only with `predecessorOverrideReason` |
| `allowedPaths` | Repo-relative prefixes. Empty is not assignable |
| `acceptance` | Non-empty |
| `verificationMethod` | Non-empty |
| `status` | One allowed value |
| `transitions` | Append-only. Each has `from`, `to`, `at`, `actor`, `reason` |
| `attempts` | Append-only. Indexes start at 1 with no gaps |
| `contractVersions` | Append-only material snapshots |
| `maxAttempts` | Defaults to 3. Cannot exceed the project policy |

Creation is a transition from no status to `PENDING` with reason `created`.

Completion for a worker is `IMPLEMENTED` plus a review id. Completion for QA is `VERIFIED` plus a QA id. Completion for the Client is `ACCEPTED`.

## 2. Dependency model

The graph is the set of `dependsOn` edges. There is no Cursor queue.

A task is **ready** only when all of these hold:

- `status` is `PENDING`
- every dependency id exists
- every dependency's status is at least `requiredPredecessorStatus`
- `requiredPredecessorStatus` is present
- acceptance, verification method, and `allowedPaths` are non-empty
- `allowedPaths` does not intersect any `IN_PROGRESS` task

Otherwise it is **waiting** or invalid. Ready and waiting lists are disjoint.

An edge that names a missing id makes the task waiting and records the defect. It does not start the task.

Interrupted work: if a session ends while status is `IN_PROGRESS` and no transition explains it, the next Recovery Reader writes a recovery record and sets the task `BLOCKED` with reason `interrupted` before new edits.

Failed work: cause stored and status set to `BLOCKED`, not `IN_PROGRESS` and not `PENDING`. A retry creates the next attempt only when `attempts.length < maxAttempts` and the attempt is not in a denied action class. That retry is a transition from `BLOCKED` to `IN_PROGRESS`. Otherwise the task stays `BLOCKED`. `PENDING` is only the status before the first start.

## 3. Persistent state

| Store | Path | Authority for |
|---|---|---|
| Control records | `projects/<id>/control/**/*.json` and append-only `.jsonl` | Task status, dispatch truth, QA, recovery |
| Narrative | `CLIENT_BRIEF.md`, `REQUIREMENTS.md`, `DECISION_LOG.md`, this architecture set | Intent, requirements, decisions, design |
| Projection | `PROJECT_STATE.md`, `SESSION_HANDOFF.md` | What the next session reads first. Regenerated from control records |
| Git | commit history and working tree | What files actually contain |
| Tests | future test output cited by a QA record | Whether behavior ran |

A projection that disagrees with JSON is stale. A JSON record that says a test passed is not the test output. The QA record must point at the command and the summary.

Writes are whole-file replacements for JSON objects, after the previous version is already inside `contractVersions` or `transitions` when the change is material. A crash mid-write leaves invalid JSON. Invalid JSON is not a successful state. Recovery treats it as a mismatch, keeps the last valid git blob if one exists, and does not guess missing fields.

## 4. Memory separation

**Organization memory**, shared and not project business rules:

- `organization/constitution.md`
- `organization/governance/`
- `organization/operating-model/`
- `organization/knowledge/` for templates and the memory rules
- `.cursor/rules/`, `.cursor/agents/`, `.cursor/skills/` as shared behavior

**Project memory**, only for `orchestration-engine` unless a handoff names another id:

- `projects/orchestration-engine/CLIENT_BRIEF.md` and requirements
- `DECISION_LOG.md` entries scoped Project
- architecture documents
- `control/`
- risks, tasks, evidence, handoff

The checker rejects a control record whose `projectId` is not the active id. Loading `projects/<other>/REQUIREMENTS.md` during this project's session is a contamination defect unless the handoff's one next action names that other id. Promoting a lesson into `organization/` is a separate reviewed edit, never an automatic copy of a client rule.

A-04 is satisfied today by one project brief. The model does not assume that remains true.

## 5. Evidence model

Every material act stores `at`, `actor`, `taskId`, and `outcome`.

| Act | Record |
|---|---|
| Intake, analysis, plan | The corresponding JSON |
| Contract change | A new `contractVersions` entry |
| Dispatch | A jsonl line with `invoked` and `invocationId` or null |
| Status change | A transition |
| Integration | A review |
| QA | A QA record with `authoringInvocationId` and `qaInvocationId` |
| Retry | An attempt with the next index |
| Recovery | `control/recovery/<id>.json` citing `git log -1` and `git status` |

`VERIFIED` without a QA PASS is an integrity failure. `invoked: true` with a null invocation id is an integrity failure. An invocation id alone does not complete the task.

What is true after ENG-01 increment 1 (2026-11-28):

- The schema is stored in `control/schema/` and checked by `checker/`.
- The live control tree has been read by `python -m checker control --project-id orchestration-engine`, which returned `ok: true`. That tree contains policy and schema only.
- It has not been **reconciled** as a committed git snapshot. The project directory is still untracked.
- Recovery has **not been tested** by closing Cursor. A-01 stays deferred. NFR-REL-01 is not verified.

## 6. Recovery model

On session open:

1. Read the handoff projection and the paths it names.
2. Read control JSON if present.
3. Run `git status` and `git log -1`.
4. If the handoff is missing, the commit differs, a task status differs, or JSON is invalid, write the recovery record first.
5. Reconstruct phase, active task, and one next action from the newest valid control records and the git evidence.
6. Only then edit product or control files.

Stored, reread, reconciled, and tested stay four separate labels on the recovery record: `filesPresent`, `filesRead`, `gitCompared`, `restartTested`. ARCH-01 sets no live record. A future AC-09 pass requires `restartTested: true`.

## 7. Secrets

Control records have no secret, token, cookie, or key fields. The checker fails a file that contains a private-key header. The failure report includes the path and not the matched secret text. `.gitignore` continues to ignore `.env`, credential files, and private key names. Those ignores are not a substitute for the content check.
