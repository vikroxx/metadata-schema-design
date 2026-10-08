---
name: chatql-catalog-development
description: Plan, implement, or review ChatQL datasource and engine catalogue APIs, metadata onboarding, and Celery workers. Use for catalogue admin flows and persistence/runtime integration, alongside the existing API development skill. Not a replacement for chat or query-library implementation guidance.
---

# ChatQL catalogue development

This skill captures the datasource/Oracle UX and catalogue architecture discussed
through 2026-10-09. It is a target design, not evidence that the feature exists.
Use it for the scoped task requested; do not scaffold every proposed component.

## Start here

1. Read the repository's current API instructions and
   `../chatql-api-development/SKILL.md` when present. Preserve its identity,
   ownership, transaction, migration and testing rules.
2. Inspect the current checkout, affected callers, models and tests. The separate
   design-artifact repository and its wireframes are not application code.
3. Read [layout and boundaries](references/layout.md) for all catalogue work.
4. For datasource/Oracle endpoints, schemas or explorer behavior, read
   [CRUD and UX contracts](references/crud-flows.md).
5. For background ingestion, progress, retries or deployment, read
   [Celery and worker flows](references/celery-flows.md).
6. Before committing to a new contract or model field, check
   [decisions and verification](references/decisions-and-verification.md).

## Agreed constraints

- Only datasource management is engine-agnostic within the catalogue feature.
  Connection validation/discovery and metadata operations are engine-specific.
- Engine services live in `app/services/catalog/<engine>/api.py` and `tasks.py`.
  Datasource services live in `app/services/catalog/datasource.py`.
- Actual HTTP routes live under `app/api/v1/catalog`. API schemas live under
  `app/schemas/catalog`. SQLModel table classes remain in the database layer.
- Celery-decorated wrappers live under `app/tasks/catalog/<engine>.py`; business
  implementation belongs in the service `tasks.py`. Configuration lives in
  `app/workers/celery_app.py`. No mandatory `dispatch.py` initially.
- A datasource can contain multiple compatible databases/targets. It is the
  queryable abstraction selected by chat users, not a connection or cluster.
- Admins enter an authorized connection environment-reference name, never raw
  credentials/connection strings. API and workers resolve approved configuration.
- Work at table/target/graph-entity or bounded-batch granularity, not one Celery
  task per column/field. Keep request sessions out of background work.
- Keep current metadata/statistics on entity records. No metadata-version/run
  history tables or audit-history screens are part of the approved scope.
- UI edits change application catalogue metadata, never source database DDL or
  source records. Preserve human edits during automated refresh.
- Do not replace existing chat/LangGraph workflows with catalogue CRUD or Celery.

## Evidence and decision discipline

The folder structure above was explicitly agreed. Detailed route tables and
worker stage names in the references are proposed defaults for implementation
planning; unresolved operational/storage choices are identified separately.
Do not turn a recommendation into an approved migration or public contract.

If older guidance shows flat `services/catalog/oracle.py`, reconcile that layout
with the newer engine-folder decision in scoped documentation/code changes.
Do not rewrite unrelated API conventions or change existing public URLs as a
side effect of internal reorganization.

## Completion contract

For implementation, report affected contracts, test results, migration status,
remaining decisions, and any unverified runtime integration. For documentation
work, distinguish implemented behavior from planned behavior and verify links.
Loading this skill does not authorize database mutations, deployments, Git
publication or changes outside the user's current task.
