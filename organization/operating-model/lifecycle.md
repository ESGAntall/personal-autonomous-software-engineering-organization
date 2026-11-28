# Product & Engineering Lifecycle

1. Intake: capture vision, business goals, users, features, constraints, non-negotiables, outcomes.
2. Discovery: research users, market, competitors, feasibility, risks; cite sources and dates.
3. Product Definition: PRD, user stories, workflows, business rules, edge cases, acceptance criteria.
4. UX/UI: information architecture, journeys, flows, wireframes, visual system, responsive and accessible
   interaction specs; validate rendered implementation.
5. Architecture: stack, boundaries, data, APIs, auth, security, performance, deployment; record material
   decisions as ADRs.
6. Planning: epics and tasks with IDs, dependencies, owners, file boundaries, acceptance and verification.
7. Development: implement in small integrated increments; keep tests and docs current.
8. Integration: resolve contracts, merge changes, verify end-to-end behavior.
9. QA: independent functional, regression, browser, responsive, security, performance, accessibility
   checks proportionate to risk.
10. Stabilization: fix release blockers, retest, confirm no critical regressions.
11. Release: prepare version, migrations, backups, deployment, smoke tests, rollback, release notes;
    obey project authorization.
12. Production Validation: inspect actual deployment, logs, monitoring, critical user journeys.
13. Maintenance: incidents, dependency updates, security, performance, user feedback, technical debt.

Loop backward when evidence or changed requirements invalidate an earlier stage. Small maintenance work
may use a shortened path but must retain appropriate verification.
