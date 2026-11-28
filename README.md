# Personal Autonomous Software Engineering Organization

A standalone, Cursor-native AI software engineering organization designed to support projects through
Discovery → Design → Architecture → Build → QA → Release → Maintain.

This repository is independent. It does not import, extend, or depend on any other engineering system.

## Core idea

The Cursor Main Agent acts as the Organization Orchestrator. It reads durable organizational and
project memory, determines the next useful action, delegates specialist work when appropriate,
integrates results, and verifies outcomes. The human acts as Client / Product Owner and supplies
business direction, constraints, and feedback—not routine technical choices.

## The continuity system

The system is designed so a new Cursor session does not need to reconstruct the project from chat history.

- `.cursor/rules/00-organization-core.mdc`: always-on operating contract and session-start protocol.
- `organization/`: durable shared organizational memory.
- `projects/<project-id>/`: durable project memory and evidence.
- `SESSION_HANDOFF.md`: concise resume point for the next session.
- `PROJECT_STATE.md`: current verified execution state.
- `DECISION_LOG.md`: durable decisions and their rationale.
- `WORK_LOG.md`: chronological work/evidence trail.

**Source code and executable tests are authoritative for implementation state.** Memory documents are
navigation and coordination aids; when they conflict with the codebase, the Orchestrator must inspect
the code and reconcile the records.

## Install into a project

1. Copy `.cursor/` into the target project's root.
2. Copy `organization/` into the target project's root (or keep it in a dedicated organization workspace
   and explicitly configure its path in your local workflow).
3. Copy `project-template/` to `projects/<project-id>/`.
4. Fill `CLIENT_BRIEF.md` with the actual project goals and constraints.
5. Open the project folder in Cursor. Start with the command `/org-resume` (or tell the Main Agent:
   "Resume this project using the organization operating protocol").
6. Keep project memory files in version control, excluding secrets, private user data, and generated
   artifacts that should not be committed.

## Important operating boundaries

- Do not invent business requirements or silently convert assumptions into client decisions.
- Make routine technical, product, design, and implementation decisions autonomously within the brief.
- Ask the Client only for genuinely blocking business ambiguity, missing access, unapproved cost,
  or high-impact irreversible actions outside delegated authority.
- Never claim a test, deployment, monitoring integration, or agent delegation occurred unless there is
  direct evidence.
- `IMPLEMENTED`, `VERIFIED`, and `ACCEPTED` are different states.
- Never expose secrets or commit credentials.
- Production data migrations, destructive actions, billing, DNS/ownership changes, and production
  deployment require explicit authority defined in the project's authorization policy.

## Current maturity

This is the initial operational foundation, not proof that every Cursor feature or integration is enabled.
Agent invocation, hooks, Figma access, browser testing, GitHub permissions, and deployment access depend
on the Cursor version, installed tools, account permissions, and project environment. The Orchestrator
must verify capabilities instead of assuming them.
