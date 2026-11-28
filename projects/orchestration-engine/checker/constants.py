"""Names taken from the architecture data model and ADR-0014 / ADR-0015."""

ACTIVE_PROJECT_ID = "orchestration-engine"
POLICY_MAX_ATTEMPTS = 3

TASK_STATUSES = (
    "PENDING",
    "IN_PROGRESS",
    "BLOCKED",
    "IMPLEMENTED",
    "VERIFIED",
    "ACCEPTED",
)

# Success ladder. BLOCKED is not on it and never satisfies a predecessor requirement.
SUCCESS_LADDER = ("PENDING", "IN_PROGRESS", "IMPLEMENTED", "VERIFIED", "ACCEPTED")

ALLOWED_OWNERS = (
    "main-agent",
    "design-director",
    "engineering-architect",
    "product-director",
    "quality-director",
    "release-operations",
)

WORKER_OWNERS = tuple(owner for owner in ALLOWED_OWNERS if owner != "main-agent")

ALLOWED_ACTION_CLASSES = ("local", "research", "external", "spend", "production")
DENIED_ACTION_CLASSES = ("external", "spend", "production")

PREDECESSOR_STATUSES = ("IMPLEMENTED", "VERIFIED")

SECRET_RULE = "secret-pattern"

TASK_KEYS = {
    "projectId",
    "taskId",
    "intakeId",
    "objective",
    "scope",
    "exclusions",
    "owner",
    "dependsOn",
    "requiredPredecessorStatus",
    "predecessorOverrideReason",
    "allowedPaths",
    "acceptance",
    "verificationMethod",
    "status",
    "reviewId",
    "transitions",
    "attempts",
    "contractVersions",
    "maxAttempts",
}
TRANSITION_KEYS = {"from", "to", "at", "actor", "taskId", "reason", "outcome"}
ATTEMPT_KEYS = {"index", "at", "actor", "taskId", "outcome", "actionClass", "cause"}
CONTRACT_KEYS = {
    "at",
    "actor",
    "taskId",
    "outcome",
    "objective",
    "scope",
    "exclusions",
    "dependsOn",
    "requiredPredecessorStatus",
    "predecessorOverrideReason",
    "allowedPaths",
    "acceptance",
    "verificationMethod",
}
DISPATCH_KEYS = {"projectId", "taskId", "at", "actor", "outcome", "invoked", "invocationId"}
QA_KEYS = {
    "projectId",
    "taskId",
    "at",
    "actor",
    "outcome",
    "authoringInvocationId",
    "qaInvocationId",
    "verificationMethod",
}
