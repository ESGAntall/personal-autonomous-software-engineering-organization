"""Legal status edges. VERIFIED and ACCEPTED are not in this set."""

ALLOWED_EDGES = {
    ("PENDING", "IN_PROGRESS"),
    ("IN_PROGRESS", "IMPLEMENTED"),
    ("IN_PROGRESS", "BLOCKED"),
    ("BLOCKED", "IN_PROGRESS"),
}
