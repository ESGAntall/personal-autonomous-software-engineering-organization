---
name: implementation
description: Implement approved project tasks in small, testable increments while preserving architecture and requirements.
---

# Implementation Workflow

1. Read the task contract, project brief, relevant ADRs, and local code conventions.
2. Inspect the current implementation before editing.
3. Confirm file ownership and dependencies; avoid overlapping edits with other agents.
4. Implement the smallest coherent change that satisfies acceptance criteria.
5. Add/update tests and documentation where required.
6. Run targeted checks, then broader relevant checks.
7. Review the diff for regressions, security issues, dead code, and accidental scope expansion.
8. Report changed files, commands, outcomes, evidence, and remaining limitations.

Do not report `VERIFIED` unless the specified checks actually ran and passed.
