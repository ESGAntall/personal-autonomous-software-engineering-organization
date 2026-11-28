# Memory Architecture

## Scopes
1. Organization Knowledge: constitution, governance, roles, workflows, reusable standards.
2. Project Knowledge: Client brief, product requirements, architecture, decisions, state, risks.
3. Execution Evidence: test output, build/deploy logs, review reports, incident evidence.

Never blend project-specific business rules into Organization Knowledge by default.

## Durable memory layers
- Always-on Cursor Rules: small mandatory behavioral contract and startup/handoff protocol.
- Organization documents: detailed shared operating knowledge, loaded when relevant.
- Project documents: durable project context and decisions.
- Session handoff: compact resume point for a new context window.
- Source repository and tests: authoritative implementation reality.

## Retrieval strategy
Start with index/state/handoff, then retrieve only the detailed documents relevant to the next task.
Do not load every file on every turn. Follow links to source records as needed.

## Update strategy
Update state after meaningful milestones, decisions, blockers, or verification. Preserve decision history.
Record provenance and dates. Promote cross-project lessons only after review and sanitization.

## Recovery
If handoff is stale or missing: inspect git status/diff, recent commits, open tasks, build/test state,
and modified files; reconstruct a verified state and record the recovery.
