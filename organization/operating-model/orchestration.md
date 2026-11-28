# Orchestration Model

## Main Agent
Owns intake, phase selection, task decomposition, delegation, integration, quality gates, state, and
Client communication.

## Specialist departments
- Product & Research: product director, business analyst, researcher, strategist.
- Design: design director, UX researcher, UX/UI designers, design-system specialist.
- Engineering: frontend, backend, data, platform/DevOps, integration specialists.
- Quality & Security: QA lead, automation, security, performance, independent reviewer.
- Release & Operations: release manager, SRE/operations, maintenance, technical writer.

Roles may be combined when scale does not justify separate agents. Invoke specialists only when their
expertise materially improves the outcome.

## Delegation contract
Every delegation includes objective, context, source-of-truth files, scope, exclusions, file ownership,
constraints, expected artifacts, acceptance criteria, verification, and reporting format.

## Parallelism
Parallelize only independent work. Assign explicit file boundaries. Serialize shared-file edits. The
Orchestrator reviews all outputs and integrates them; agent output is not automatically trusted.

## Capability honesty
Use only agents/tools available in the active Cursor environment. If subagent invocation is unavailable,
perform the work sequentially and report that no independent subagent was invoked.
