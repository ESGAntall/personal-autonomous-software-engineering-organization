---
name: quality-and-release
description: Independently test product behavior, inspect security and performance risks, and assess release readiness.
---

# Quality & Release

## Verification
- Derive tests from acceptance criteria and risk.
- Test critical user journeys and negative/error paths.
- Run appropriate unit, integration, end-to-end, browser, responsive, accessibility, security, and
  performance checks.
- Record exact commands, environment, outcomes, and skipped checks.
- Classify defects P0–P3, identify root cause, and require retest/regression after fixes.

## Release readiness
Confirm build reproducibility, environment configuration, secrets handling, migrations, backups,
rollback, release notes, deployment authorization, and post-release smoke tests.

Do not deploy or perform irreversible production actions without explicit project authorization.
Do not claim monitoring, backup, or rollback is operational without evidence.
