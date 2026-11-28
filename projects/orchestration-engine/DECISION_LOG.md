# Decision Log

Append material decisions. Do not silently rewrite history.

Classification: each entry is a Decision. Client wording that the PO locked is also Client Input. Items not locked by the PO stay PROPOSED.

## ADR index

| ID | Decision | Status | Date | Record |
|---|---|---|---|---|
| ADR-0001 | Git foundation stores organization system and project memory | ACCEPTED | 2026-11-28 | Below |
| ADR-0002 | First internal project is `orchestration-engine` | ACCEPTED | 2026-11-28 | Below |
| ADR-0003 | Engine purpose, users, scope, and quality bar | ACCEPTED | 2026-11-28 | Below |
| ADR-0004 | Technical choices stay inside delegated authority | ACCEPTED | 2026-11-28 | Below |
| ADR-0005 | Scope limits: no SaaS, no unproven backend, no external org dependency, no unauthorized production | ACCEPTED | 2026-11-28 | Below |
| ADR-0006 | P0 audit recommendation for how the engine might be structured | SUPERSEDED | 2026-11-28 | Below |
| ADR-0011 | Local deterministic control plane supersedes the markdown-only loop | ACCEPTED | 2026-11-28 | Below |
| ADR-0012 | Dependent tasks default to waiting for VERIFIED | ACCEPTED | 2026-11-28 | Below |
| ADR-0013 | JSON control records are the execution record; Markdown is a projection | ACCEPTED | 2026-11-28 | Below |
| ADR-0014 | Local retries are finite; paid retries are forbidden | ACCEPTED | 2026-11-28 | Below |
| ADR-0015 | Dispatch truth and a separate QA invocation | ACCEPTED | 2026-11-28 | Below |
| ADR-0007 | Product acceptance of the engine | ACCEPTED | 2026-11-28 | Below |
| ADR-0008 | External services stay outside Cursor until a separate approval | ACCEPTED | 2026-11-28 | Below |
| ADR-0009 | Authorized spending limit is zero | ACCEPTED | 2026-11-28 | Below |
| ADR-0010 | No production authority until a separate PO decision | ACCEPTED | 2026-11-28 | Below |

## ADR-0001: Git foundation stores the organization and project memory

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner, executed in TASK P0-02
- Scope: Organization

## Context

The P0 audit found `.gitignore` ignoring `.cursor/`, `organization/`, `project-template/`, and `projects/`, with no commit on `main`.

## Decision

PO approved R0. The foundation commit is `d49bcaafc5145f57dee8837766b187cdbaeb39a1` on `main`, message `chore: establish organization repository foundation`.

## Alternatives considered

Leave the broad ignore rules. Rejected by the PO when R0 was approved.

## Rationale and evidence

`git log -1` in P0-02 showed that hash. `git status --short` was empty after the commit. Secret and artifact patterns remain ignored.

## Consequences / trade-offs

Project markdown under `projects/` can be committed. This decision does not by itself commit the P0-03 files.

## Revisit triggers

A later ignore rule would exclude `projects/orchestration-engine/` or `.cursor/` again.

## ADR-0002: First internal project is orchestration-engine

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

The repository had `project-template/` and an empty `projects/` directory.

## Decision

Initialize `projects/orchestration-engine/` as the first internal project. This task fills the project record only.

## Alternatives considered

Continue with no project id. Rejected by the PO in TASK P0-03.

## Rationale and evidence

Client Input in the P0-03 task text.

## Consequences / trade-offs

Resume instructions for a new session point here, not at repository root.

## Revisit triggers

The PO names a different active project.

## ADR-0003: Engine purpose, users, scope, and quality bar

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

The PO defined the first product increment in TASK P0-03.

## Decision

Record the purpose, users, in-scope capabilities, and quality bar exactly as written in `CLIENT_BRIEF.md` under Client Input. Phase starts at DISCOVERY. No implementation is included in that decision.

## Alternatives considered

None recorded by the PO.

## Rationale and evidence

Client Input, TASK P0-03.

## Consequences / trade-offs

Later design must cover every in-scope capability or explicitly return an unmet item to the PO. Quality claims need evidence before VERIFIED.

## Revisit triggers

The PO changes the brief.

## ADR-0004: Technical choices stay inside delegated authority

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

The organization autonomy policy already separates D3 Orchestrator choices from D4 Client choices.

## Decision

**Client Input.** AI decides technology, architecture, and technical solution inside the authorized scope. The Client takes part for business decisions or risks that need approval.

## Alternatives considered

Escalate routine technical choices to the PO. Not selected.

## Rationale and evidence

Client Input, TASK P0-03, consistent with `organization/governance/autonomy-policy.md`.

## Consequences / trade-offs

An architecture choice still requires research and a recorded decision before implementation. This ADR does not pre-approve an unresearched design.

## Revisit triggers

A choice needs spending, production action, or a change to business outcome.

## ADR-0005: Scope limits

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

The PO listed exclusions in TASK P0-03.

## Decision

**Client Input.**

- Do not create an independent AI SaaS platform.
- Do not build a separate backend/server unless it is shown to be necessary.
- Do not depend on portfolio-engineering-system.
- Do not automatically perform a production action that has not been authorized.

## Alternatives considered

None recorded.

## Rationale and evidence

Client Input, TASK P0-03.

## Consequences / trade-offs

"Necessary" for a backend is not yet defined by evidence. Until a later finding records that necessity, Discovery and any first design stay inside the Cursor project.

## Revisit triggers

A Discovery finding shows a required capability that Cursor project files cannot provide.

## ADR-0006: P0 audit structural recommendation

- Status: PROPOSED
- Date: 2026-11-28
- Owner: P0-01 audit recommendation. Not accepted by the PO.
- Scope: Project

## Context

The P0 audit suggested a documentation-and-Main-Agent loop: tracked project state, task contracts, recorded dispatch, a separate QA pass, and hooks only later. The audit labeled that text Recommendation, not Decision.

## Decision

No architecture decision is accepted. Do not implement from this recommendation. Discovery (P1-01, P1-02, P1-03) has to accept, revise, or reject it with evidence.

## Alternatives considered

Treat the audit text as the design. Rejected for this record because it was not researched or approved as a decision.

## Rationale and evidence

P0-01 report section "Recommended Architecture for Orchestration Engine". No PO acceptance of that section appears in TASK P0-02 or TASK P0-03.

## Consequences / trade-offs

The next session must not start engine implementation from ADR-0006.

## Revisit triggers

P1-03 produces a specification the PO or delegated authority accepts.

The 2026-11-28 P1-03 task was a Discovery exit review, not that specification. This ADR stays PROPOSED. Architecture must accept, revise, or reject it. The text above is unchanged.

## Disposition recorded by ARCH-01

- Current disposition: **SUPERSEDED** by ADR-0011 on 2026-11-28.
- The historical status line `PROPOSED` and the original decision text above are retained.
- What is kept: durable task records, explicit contracts, a dispatch record, and a QA pass that is not the authoring pass. Hooks stay off the critical path.
- What is replaced: using Markdown prose and the Main Agent's memory as the only control over dependencies, retries, file ownership, and VERIFIED. Those rules are deterministic predicates over JSON control records. A later local checker executes them. That checker is not built in ARCH-01.

## ADR-0007: Product acceptance of the engine

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

Q-01 asked which observable outcome the Client will use to accept the engine. This is product acceptance, not the condition for leaving Discovery.

## Decision

**Client Input, TASK P1-03.**

- All ten acceptance scenarios AC-01 through AC-10 must PASS before the engine is proposed to the Client for acceptance.
- The non-functional requirements must be verified.
- No open defect may seriously affect Security, Data Integrity, or Recoverability.
- Independent QA evidence is required.
- IMPLEMENTED, VERIFIED, and ACCEPTED stay distinct.
- The Client makes the final ACCEPTED decision.

## Alternatives considered

Use the Discovery exit criteria as product acceptance. Not selected. The PO separated the two.

## Rationale and evidence

PO instruction in TASK P1-03. Scenarios AC-01 through AC-10 are defined in `ACCEPTANCE_CRITERIA.md` and are not yet executed.

## Consequences / trade-offs

Architecture may start without any scenario PASS. Implementation cannot be proposed for Client acceptance until this decision is met. A document that exists is not a PASS.

## Revisit triggers

The PO changes the acceptance bar.

## ADR-0008: External services stay outside Cursor until a separate approval

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

Q-02 asked whether any service other than Cursor is in scope.

## Decision

**Client Input, TASK P1-03.**

- Integration with a service outside Cursor is not allowed yet.
- Research on the Internet, official documentation, and public GitHub is allowed within the Product Brief.
- Connecting an account, API, plugin, or other external service needs a separate PO approval.

## Alternatives considered

Allow any external service the Orchestrator finds useful. Not selected.

## Rationale and evidence

PO instruction in TASK P1-03. P1-02 did not approve another product dependency.

## Consequences / trade-offs

Reading public docs is allowed. A runtime dependency on an external account or API is not. This does not authorize paid calls (ADR-0009).

## Revisit triggers

The PO approves a named external service.

## ADR-0009: Authorized spending limit is zero

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

Q-03 asked what spending limit is approved.

## Decision

**Client Input, TASK P1-03.** The authorized budget is 0. Do not call a paid service. Do not take an action that can incur cost.

## Alternatives considered

Leave spending unspecified. Not selected. The PO set the limit at zero.

## Rationale and evidence

PO instruction in TASK P1-03.

## Consequences / trade-offs

A retry or tool that spends money is not authorized. NFR-REL-02 stays at a refused retry until a finite limit exists, and any limit that would spend money still needs a new PO decision. `REQUIREMENTS.md` previously said the spending limit was an open question. That sentence is superseded for the limit by this ADR. The requirement text was not rewritten.

## Revisit triggers

The PO sets a non-zero budget.

## ADR-0010: No production authority until a separate PO decision

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner
- Scope: Project

## Context

Q-04 asked which production actions, if any, will be authorized later.

## Decision

**Client Input, TASK P1-03.**

- Production deploy is not authorized.
- DNS, billing, ownership, and production access changes are not authorized.
- Destructive or hard-to-reverse data actions are not authorized.
- Any future production authority needs a separate PO decision.

## Alternatives considered

Treat the organization default as a future grant. Not selected.

## Rationale and evidence

PO instruction in TASK P1-03. Consistent with ADR-0005 and the release probe `DEPLOY_NOT_AUTHORIZED`. This ADR does not replace ADR-0005. It answers the open question ADR-0005 left for later.

## Consequences / trade-offs

Architecture and implementation stay inside the workspace. No production runbook can be described as authorized.

## Revisit triggers

The PO records a named production authorization.

## ADR-0011: Local deterministic control plane

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Main Agent, under ADR-0004
- Scope: Project

## Context

The engine must track dependencies, retries, file ownership, and evidence across Cursor sessions. P1-02 found no Cursor dependency queue, no persistent execution memory, and no proof that a started agent later fails visibly. ADR-0006 proposed a Markdown-and-Main-Agent loop and remained a proposal.

## Decision

Adopt a local control plane. JSON records under the active project are the execution system of record. The Main Agent is the only coordinator. Subagents execute bounded tasks only when a real invocation happens. A later local checker, with no network and no server, evaluates the transition rules. Markdown handoff and project state are projections of the JSON records, not the authority for task status.

This decision supersedes ADR-0006. The original ADR-0006 text is kept.

## Alternatives considered

- Markdown-only operating procedure. Rejected as the control plane because dependency, retry, and ownership rules would live in model memory.
- A separate backend or hosted service. Rejected. One local user, git as the history, and ADR-0005. No Must requirement needs a listening server.
- A database server. Rejected for the same reason.

## Rationale and evidence

P1-02: five subagents can be invoked and return; rules load; commands and most hooks were not verified. `python --version` in ARCH-01 returned `Python 3.15.2`, so a later stdlib checker has a local runtime. That checker is not written in this task.

## Consequences / trade-offs

The first implementation increment is the record schema and the checker, not a chat workflow. Until the checker exists, a transition the agent claims is not VERIFIED. Git diffs of JSON are noisier than prose and are reviewable.

## Revisit triggers

A Must requirement cannot be met by local files plus the Main Agent. That finding is required before any server is proposed.

## ADR-0012: Dependent tasks default to waiting for VERIFIED

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Main Agent, under ADR-0004
- Scope: Project

## Context

FR-DEP-02 forbids start while the required predecessor status is blank. Q-06 and A-03 left the usual status unset. ADR-0007 requires independent QA before Client acceptance.

## Decision

The default required predecessor status is `VERIFIED`. A contract may set `IMPLEMENTED` only by naming that status and a reason. A blank value still blocks the dependent task. Cursor is not assumed to order the work.

## Alternatives considered

- Default `IMPLEMENTED`. Faster, and lets downstream work build on untested output. Not selected.
- Leave the default blank forever. Safe but forces every contract to repeat the same choice. Not selected as the steady rule.

## Rationale and evidence

FR-QA-03 and ADR-0007. This is a technical default, not a change to the Client's acceptance bar.

## Consequences / trade-offs

Graphs move slower. A documentation task can still opt into `IMPLEMENTED` with a written reason. The choice does not spend money and does not need a new PO decision unless it changes what the Client accepts.

## Revisit triggers

The PO says downstream work may start on a weaker status as a business rule.

## ADR-0013: JSON control records and a local checker

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Main Agent, under ADR-0004
- Scope: Project

## Context

FR-ST-01 requires state, tasks, and handoff to agree. FR-TC-02 requires old contract text to remain readable. The handoff must stay short (NFR-CTX-01).

## Decision

Execution records are JSON files in `projects/<project-id>/control/`. They include `projectId` on every record. Narrative documents stay Markdown. At the end of a work piece, a projection writes the handoff and the status summary from the JSON. The checker target is one Python 3 program using the standard library only, no packages, no network. ARCH-01 does not create that program or the `control/` directory.

## Alternatives considered

- YAML. Easier to hand-edit, easier to parse ambiguously. Not selected for the machine record.
- SQLite. One file and richer queries, opaque diffs. Not selected.
- Markdown as the machine record. Rejected in ADR-0011.

## Rationale and evidence

JSON parses deterministically. Python 3.15.2 is installed locally (`python --version` during ARCH-01). No package is required, so ADR-0009 is satisfied.

## Consequences / trade-offs

Agents must not hand-edit around the checker once it exists. Before it exists, an agent-applied checklist is an unverified substitute and must be labeled that way.

## Revisit triggers

The checker cannot express a Must rule without a package or a service.

## ADR-0014: Local retry bound

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Main Agent, under ADR-0004
- Scope: Project

## Context

FR-RC-02 refuses a retry when no finite limit is recorded. NFR-REL-02 left the number TBD and said a paid retry becomes a Client decision. ADR-0009 sets spend at 0.

## Decision

Project policy `maxAttempts` is 3 for local work that cannot spend money: one initial attempt plus two retries. Each attempt is a separate record. A missing limit refuses the retry. Any attempt that would call a paid service or an unapproved external service is refused regardless of the count.

## Alternatives considered

- No numeric default, refuse forever. Meets FR-RC-02 and blocks useful local recovery. Not selected.
- Unlimited local retries. Violates FR-RC-02. Not selected.

## Rationale and evidence

The bound is local file and Cursor work. It does not authorize spend. P1-02 did not show a platform retry queue, so the control record holds the count.

## Consequences / trade-offs

Three is a policy, not a measured optimum. A task may set a lower max. It may not set a higher max without a new ADR.

## Revisit triggers

Evidence that three attempts are too few or too many for local work, or the PO raises the budget.

## ADR-0015: Dispatch truth and separate QA

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Main Agent, under ADR-0004
- Scope: Project

## Context

FR-DP-02, FR-QA-01, and FR-QA-03. P1-02 invoked five project subagents and also showed an invalid id fails visibly. It did not show a started agent later hanging. Calling an agent is not completion.

## Decision

The dispatch allow-list is the five files in `.cursor/agents/` that P1-02 actually invoked: `design-director`, `engineering-architect`, `product-director`, `quality-director`, `release-operations`. `invoked` is true only when a runtime invocation id is stored. Otherwise the assignee is the Main Agent and `invoked` is false. A task becomes `VERIFIED` only from a QA record whose invocation id is different from the authoring invocation, whose method matches the contract, and whose verdict is PASS. The Main Agent does not set `VERIFIED` on its own authoring pass. `ACCEPTED` is set only from a recorded Client decision.

## Alternatives considered

- Treat the same Main Agent turn as independent QA. Rejected. It fails FR-QA-01.
- Require a subagent for every task. Rejected. FR-DP-04 allows sequential Main Agent work when invocation is unavailable, and that work stays unverified until a separate QA pass exists.

## Rationale and evidence

P1-02 tokens and agent ids in `CURSOR_CAPABILITY_AUDIT.md`. Quality-director rejected a claim that a requirements file meant the engine was verified.

## Consequences / trade-offs

`VERIFIED` is unavailable when a second invocation cannot be run. That is the required failure, not a shortcut.

## Revisit triggers

A later check shows a subagent invocation id cannot be recorded. Then `VERIFIED` stays unavailable until a replacement evidence rule is accepted.

## ADR-0016: Organization Console is a local read-only UI

- Status: ACCEPTED
- Date: 2026-11-28
- Owner: Client / Product Owner. Recorded by the Main Agent.
- Scope: Organization. This is the active decision log, so the record is stored with the orchestration-engine project.

## Context

The Product Owner authorized the first working user interface for the organization. The console is organization-level software. It is not a screen inside `projects/orchestration-engine/` and it is not a client project's source tree. Execution state already lives in JSON control records. Markdown remains documentation.

## Decision

The console lives at the repository root in `console/`. The backend is Python standard library only. The frontend is HTML, CSS, and vanilla JavaScript. There are no npm dependencies, frontend frameworks, external CDNs, external font services, or third-party APIs. The HTTP server binds only to `127.0.0.1`, default port `8765`, and starts with `python -m console` from the repository root. It is a local filesystem adapter for the UI. It reads organization and project information from this repository. Existing JSON control records remain the source of truth for execution state. The UI must not fabricate agents, task counts, execution results, or activity. Configured agent definitions are not shown as running unless a live runtime record exists. This version is read-only: no mutation API and no control that pretends to execute work.

## Alternatives considered

- Put the UI inside `projects/orchestration-engine/`. Rejected. The console has to work across projects and must not become one project's source tree.
- Add a database or an external web framework. Rejected. The PO required the standard library, local files, and no external service.

## Rationale and evidence

The PO instruction ORG-UI-01, 2026-11-28, states these constraints as the authorized architecture.

## Consequences / trade-offs

The engine does not gain a scheduler, a worker loop, or a write API. A reader of the console sees only records that exist on disk. Missing records stay empty. The server is for the local machine only.

## Revisit triggers

The PO authorizes mutation, authentication, a different port, or a bind address other than loopback.
