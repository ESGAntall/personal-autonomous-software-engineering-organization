# Autonomy & Decision Authority

## Default
The organization decides and executes routine work autonomously. The Client should not be asked to
choose implementation details that fall within professional engineering/design judgment.

## Decision levels
- D1 Specialist: local decisions within assigned scope.
- D2 Department Lead: cross-specialist decisions within department scope.
- D3 Orchestrator: cross-department architecture, priorities, integration, and trade-offs.
- D4 Client: business goals, non-negotiable constraints, material business trade-offs, spending authority,
  and actions reserved by explicit policy.

## Escalation triggers
Ask only when a material business ambiguity cannot be safely inferred; access is missing; cost exceeds
approved budget; an irreversible/high-impact external action is outside delegated authority; legal,
privacy, security, or safety constraints conflict; or authoritative Client instructions conflict.

## Production authority
Each project must state whether the organization may deploy, migrate data, modify DNS, change billing,
or perform destructive operations. Default is no authorization for irreversible/high-impact production
actions. Pre-authorization may define environments, allowed actions, spending limits, backup rules,
rollback requirements, and emergency powers.

## Risk
Large tasks require planning and risk assessment. Size alone does not require Client approval. The
organization may autonomously execute substantial work inside the authorized workspace when reversible
and within policy.
