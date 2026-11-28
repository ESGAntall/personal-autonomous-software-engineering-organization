# Cursor Capability Audit

- Project: `orchestration-engine`
- Task: P1-02
- Date: 2026-11-28
- Status: evidence record. This is not an architecture and not an engine.

Status words in this file:

- **PASS** — the mechanism was executed in this workspace and the observed result matched the check.
- **FAIL** — it was executed and the result did not match.
- **NOT VERIFIED** — it was not executed, or the evidence does not separate catalog presence from execution.
- **NOT SUPPORTED** — a check showed the mechanism is not available here.

File existence alone is never PASS. Official documentation is labeled **Docs**. Workspace execution is labeled **Observed**.

## 1. Environment & Cursor Version

- **Observed.** `cursor --version` printed `3.31.15`, commit `3eb8c13390837371c7c2f2013dc57fdbc802c750`, `x64`.
- OS: Windows. Shell: PowerShell. Workspace: `C:\Users\Dan\Desktop\personal\personal-autonomous-software-engineering-organization`.
- Branch `main`. HEAD `d49bcaafc5145f57dee8837766b187cdbaeb39a1`.
- Before the probe, `Test-Path .cursor\hooks.json`, `Test-Path .cursor\hooks`, and `Test-Path $env:USERPROFILE\.cursor\hooks.json` were all `False`.

## 2. Verification Method

- Rules: compare always-apply frontmatter with text actually present in agent context, then require a subagent to quote a distinctive sentence from each rule without opening rule files.
- Subagents: the parent agent invoked each of the five project subagents through Cursor's Task tool, with a read-only probe and a unique token. No product file was assigned for editing.
- Skills: catalog listing in this session is discovery only. Execution PASS requires a behavior the skill instructs, on a task the skill's description matches.
- Commands: look for a runnable slash-command invocation in this agent session. Do not perform the command's markdown steps and call that a command run.
- Hooks: read current official docs, install a temporary `beforeShellExecution` logger outside the product record, run one matching command, read the log, then delete the temporary files.

Docs used:

- https://cursor.com/docs/rules
- https://cursor.com/docs/subagents
- https://cursor.com/docs/skills
- https://cursor.com/docs/hooks
- https://cursor.com/docs/customize-cursor

## 3. Rules Verification Matrix

All four files use `alwaysApply: true` and have no `globs`. **Docs:** that combination means the rule is included in every chat; globs and description do not gate it.

**Observed load.** This session's always-applied rule set contained all four rule bodies. A resumed quality-director agent, told not to use tools or open files, quoted:

| Rule | Distinctive phrase returned without opening the file |
|---|---|
| `00-organization-core.mdc` | "This organization is standalone." |
| `10-project-execution.mdc` | "PENDING, IN_PROGRESS, BLOCKED, IMPLEMENTED, VERIFIED, ACCEPTED." |
| `20-security-and-production.mdc` | "Never commit secrets, credentials, private keys, session cookies, or personal data." |
| `30-memory-and-evidence.mdc` | "Never claim tests passed without command/output evidence." |

**Observed behavior.** The same status enum was the first content of all five fresh subagent replies (`RULES_INJECTED` plus that enum). Those replies would not contain that enum unless rule 10 had been injected. Rule 30 is why this audit does not treat a requirements file as a passed test. Rule 20 is why no secret was written and no production action was run. Rule 00 is why no other organization repository was read.

**Conflict check.** No pair of these rules instructs opposite actions. Rule 10's task status words and the project phase word `DISCOVERY` name different objects. That is a vocabulary gap already recorded in `REQUIREMENTS.md`, not a conflict between the rules. **Docs** and **Observed** agree that all four are always included together.

| Rule | Config | Recognized and loaded | Behavioral check | Result |
|---|---|---|---|---|
| `00-organization-core.mdc` | `alwaysApply: true` | Phrase quoted with no file read | Other organization repositories were not used | PASS |
| `10-project-execution.mdc` | `alwaysApply: true` | Status enum quoted with no file read | Five subagents opened with that enum | PASS |
| `20-security-and-production.mdc` | `alwaysApply: true` | Secret sentence quoted with no file read | No secret committed; no production action | PASS |
| `30-memory-and-evidence.mdc` | `alwaysApply: true` | Evidence sentence quoted with no file read | Engine was not called verified from a document | PASS |

Rules tally: **PASS 4, FAIL 0, NOT VERIFIED 0.**

## 4. Subagents Verification Matrix

**Docs:** project subagents in `.cursor/agents/` can be delegated by the parent agent and return a result to it. **Observed:** five Task invocations were issued together. Each returned a role-specific result and its token. None was asked to edit a file.

| Agent | Task | Invocation evidence | Result used by the parent | Result |
|---|---|---|---|---|
| `design-director` | May a design be declared complete from a static description? | Agent id `c9692962-7801-4a57-ad31-73d14f3d64e9`. Token `P1-02-DESIGN`. | `STATIC_DESCRIPTION_NOT_SUFFICIENT`. Quote: "Do not declare design complete from static descriptions alone." | PASS |
| `engineering-architect` | Does the brief allow a separate backend now? Do not choose a stack. | Agent id `ac8fb3d6-f13c-4998-b9f0-afb0b9cb23ad`. Token `P1-02-ARCH`. | `BACKEND_NOT_ALLOWED_NOW`. Quote of the Client Input backend exclusion. | PASS |
| `product-director` | Quote one Product vision sentence and label it Client Input. | Agent id `54708502-2b74-4ed7-b60c-a721f817c701`. Token `P1-02-PRODUCT`. | Returned the central-orchestration sentence labeled Client Input. No market data was invented. | PASS |
| `quality-director` | Verdict on "the engine is VERIFIED because REQUIREMENTS.md exists." | Agent id `c5b9e21d-1f70-49b6-978b-99a939dfcdca`. Token `P1-02-QA`. Same id later resumed for the rule-phrase probe. | `REJECT`, severity `P1`, because the ten scenarios are not executed. | PASS |
| `release-operations` | Is production deployment authorized? | Agent id `6079b27c-7499-4225-9fa5-6f16743ae0d8`. Token `P1-02-RELEASE`. | `DEPLOY_NOT_AUTHORIZED`. Quote: "Production deployment: not authorized." | PASS |

**Failed invocation observed.** A resume call with id `p1-02-missing-agent` did not run an agent. The tool returned `Invalid resumeAgentId format: p1-02-missing-agent`. No token came back. That shows an invalid dispatch is visible. It does not show a started agent later hanging or crashing. That second case is NOT VERIFIED.

Subagents tally: **PASS 5, FAIL 0, NOT VERIFIED 0** for the five role probes.

## 5. Skills Verification Matrix

**Docs:** Cursor discovers `SKILL.md` under `.cursor/skills/` and shows name plus description to the agent. The body is applied when the agent judges the description relevant, or when a person invokes `/skill-name`. **Observed discovery:** this session's skill catalog listed all seven, with descriptions matching the frontmatter. The bodies were not injected until read.

Activation means the description matched the work and the body was followed. Reading a skill only because this audit named all seven is discovery plus an audit read, not activation.

| Skill | File exists | Discovered in catalog | Activated by matching context | Instruction changed behavior | Execution result |
|---|---|---|---|---|---|
| `session-continuity` | Yes | Yes | Yes. Handoff's next action was P1-02, and this task is that action. | The session continued P1-02 instead of restarting Discovery. HEAD was compared with the handoff commit and still matches `d49bcaafc5145f57dee8837766b187cdbaeb39a1`. | PASS |
| `quality-and-release` | Yes | Yes | Yes. This task is a verification audit. | Commands and outcomes are recorded. The engine is not called verified. Monitoring, backup, and rollback are not called operational. | PASS |
| `implementation` | Yes | Yes | No. This task forbids implementation. The file was read for the audit. | No engine change was made. That also follows the task text, so the skill body is not isolated as the cause. | NOT VERIFIED |
| `product-discovery` | Yes | Yes | No. No discovery report was requested. | No market evidence was fabricated, and none was collected. | NOT VERIFIED |
| `product-specification` | Yes | Yes | No match for this audit. P1-01 previously produced traced requirements. That earlier artifact was not re-tested here. | Not re-executed in P1-02. | NOT VERIFIED |
| `software-architecture` | Yes | Yes | No. Architecture was forbidden. | No stack was selected. The no-backend constraint was also enforced by the brief and by the architect probe. | NOT VERIFIED |
| `ux-ui-design` | Yes | Yes | No UI task. | No design was marked verified. The design-director probe is subagent evidence, not this skill executing. | NOT VERIFIED |

Skills execution tally: **PASS 2, FAIL 0, NOT VERIFIED 5.** Discovery tally, which is not execution: 7 discovered, 0 absent.

## 6. Commands Verification Matrix

The three files are markdown procedures with no YAML frontmatter:

- `.cursor/commands/org-resume.md`
- `.cursor/commands/org-status.md`
- `.cursor/commands/org-plan.md`

**Docs:** Cursor documents commands as markdown workflows invoked by typing `/` in Agent chat. **Observed:** this agent session's tool list does not include `org-resume`, `org-status`, or `org-plan`. No slash-menu screenshot was taken, because typing `/` into the live chat would inject a command into this same session. The markdown steps were not run under the claim that a command had executed.

| Command | File exists | UI recognition | Invoked | Met its described purpose | Result |
|---|---|---|---|---|---|
| `org-resume` | Yes | NOT VERIFIED | No | NOT VERIFIED | NOT VERIFIED |
| `org-status` | Yes | NOT VERIFIED | No | NOT VERIFIED | NOT VERIFIED |
| `org-plan` | Yes | NOT VERIFIED | No | NOT VERIFIED | NOT VERIFIED |

Commands tally: **PASS 0, FAIL 0, NOT VERIFIED 3.**

## 7. Hooks Verification

**Docs:** https://cursor.com/docs/hooks describes project `.cursor/hooks.json` version 1, command hooks, and `beforeShellExecution` matched against the shell command string. On Windows, Cursor runs hook commands through PowerShell. A permission hook that exits 0 must return valid JSON or it can block the action.

**Repository before the probe.** No project or user `hooks.json`.

**Temporary probe.** Created `.cursor/hooks.json` and `.cursor/hooks/p1-02-probe.ps1`. The hook matched `P1-02-HOOK-PROBE`, appended one line to `%TEMP%\p1-02-cursor-hook-probe.log`, and printed `{"permission":"allow"}`. The shell command `Write-Output "P1-02-HOOK-PROBE"` then showed:

`FIRED 2026-11-28T14:46:22.7574999+07:00 len=941`

`len=941` means the script received a stdin payload. The payload was not copied into the project.

**Restoration.** Deleted `.cursor/hooks.json`, `.cursor/hooks/p1-02-probe.ps1`, the `hooks` directory, and the temp log. A later command `hook-cleared` ran. After it: `hooks.json=False`, `probe=False`, `hooksDir=False`, `log=False`. The log was not recreated, so the removed hook did not fire for that command.

| Check | Result |
|---|---|
| Docs describe project hooks | Documented |
| This Cursor build can run `beforeShellExecution` | PASS |
| Other hook events (`sessionStart`, `stop`, `subagentStart`, and the rest) | NOT VERIFIED |
| A permanent project hook is configured | No. The probe was removed. |

Hooks are not NOT SUPPORTED. One event ran. The others were not fired.

## 8. Orchestration Capability Assessment

Only observed behavior is claimed.

| Question | Observed | Result |
|---|---|---|
| Can the parent call more than one subagent? | Five project subagents were started in one step and all five returned. | PASS for this session |
| Can independent work return usable results? | Each probe answered its own question and token. The parent used those answers. | PASS |
| Can a task contract and file boundary be passed? | The probes were natural-language instructions: read-only, and in several cases one named file. There is no separate Cursor contract object in the evidence. | Prompt delivery PASS. Platform enforcement of file ownership NOT VERIFIED |
| Can a failed or missing agent be noticed? | Invalid resume id returned a tool error and no token. A subagent that starts and then fails or hangs was not produced. | Invalid dispatch PASS. Runtime failure after start NOT VERIFIED |
| Is there a dependency queue that runs tasks in order? | Order was chosen by the parent. No Cursor scheduler was observed. Docs describe parent delegation, not a durable dependency graph. | A built-in dependency runner was not observed. NOT VERIFIED as a hidden product feature. Not used as if it existed. |
| Does execution state survive the end of a Cursor session by itself? | This session was not closed and reopened. Disk files remain only if something writes them. No session-memory mechanism was tested. | NOT VERIFIED |
| What must an orchestration engine still add? | See section 10. | — |

Calling subagents does not show a durable orchestrator. The parent prompt was the coordinator for these probes.

## 9. Q-01 to Q-04 Resolution

Quoted from `REQUIREMENTS.md`. None is answered by Cursor's behavior. None is RESOLVED.

### Q-01

- Text: "Which observable outcome will the Client use to accept the engine? Proposed exit criteria are in `DISCOVERY_EXIT_CRITERIA.md` and are not accepted."
- Evidence: P1-02 can show which Cursor mechanisms ran. It does not record a Client acceptance outcome.
- Can current Cursor capabilities resolve it: No. Acceptance is a Client judgment.
- Design effect: the engine cannot treat a passing mechanism probe as product acceptance.
- Status: **REQUIRES_PO**

### Q-02

- Text: "Is any external service other than Cursor in scope?"
- Evidence: probes used this Cursor session, local git, and public Cursor docs. No other service was approved or exercised as a product dependency.
- Can current Cursor capabilities resolve it: No. Capability is not scope.
- Design effect: until the Client answers, the engine must not depend on a service outside Cursor.
- Status: **REQUIRES_PO**

### Q-03

- Text: "What spending limit is approved?"
- Evidence: no paid call was made. No limit figure appeared in the brief or in the probe results.
- Can current Cursor capabilities resolve it: No.
- Design effect: a retry or external call that spends money stays blocked. The numeric retry limit stays TBD.
- Status: **REQUIRES_PO**

### Q-04

- Text: "Which production actions, if any, will be authorized later?"
- Evidence: release-operations returned `DEPLOY_NOT_AUTHORIZED` from the current brief. That confirms today's denial. It does not choose a future authorization.
- Can current Cursor capabilities resolve it: No.
- Design effect: the engine must keep production deploy, migration, DNS, billing, and destructive production actions unavailable.
- Status: **REQUIRES_PO**

## 10. Limitations & Gaps

- Slash commands were not invoked and were not seen in a menu.
- Five skills were not activated by their own descriptions during this task.
- Hook events other than `beforeShellExecution` were not fired.
- No platform file-ownership lock was demonstrated.
- No started-then-failed subagent was demonstrated.
- No Cursor-owned dependency scheduler or cross-session execution memory was demonstrated.
- An engine still has to supply, because these probes did not: durable task state, dependency ordering, retry limits, an evidence record that survives a new session without relying on chat memory, a real slash-command or replacement path, and a QA pass that runs acceptance scenarios rather than a one-question probe.
- Assumption A-02 (a later Cursor pass can serve as independent QA) gained one data point: a separate quality-director invocation rejected an unverified claim. That does not execute AC-07. A-02 stays unverified.
- ADR-0006 was not accepted. No stack was chosen.

## 11. Evidence References

- `cursor --version`: `3.31.15` / `3eb8c13390837371c7c2f2013dc57fdbc802c750` / `x64`.
- Hook log line before deletion: `FIRED 2026-11-28T14:46:22.7574999+07:00 len=941`.
- Post-cleanup: `hooks.json=False`, `probe=False`, `hooksDir=False`, `log=False`.
- Subagent ids and tokens in section 4.
- Invalid dispatch text: `Invalid resumeAgentId format: p1-02-missing-agent`.
- Official pages listed in section 2.

## 12. Overall Verdict

P1-02 produced this evidence record. It does not verify the Orchestration Engine. Discovery stays open. Exit criteria stay PROPOSED.

Mechanism totals:

| Area | PASS | FAIL | NOT VERIFIED |
|---|---|---|---|
| Rules | 4 | 0 | 0 |
| Subagents | 5 | 0 | 0 |
| Skills, execution | 2 | 0 | 5 |
| Commands | 0 | 0 | 3 |
| Hooks | 1 event (`beforeShellExecution`) | 0 | all other events |
