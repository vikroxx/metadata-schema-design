---
name: chatql-catalog-development
description: Implement or review ChatQL datasource and Oracle catalogue onboarding, explorer APIs, description editing and Celery jobs. Use alongside existing API guidance; excludes chat/query-library changes and unapproved datatype statistics.
---

# ChatQL catalogue development

Target design agreed through 2026-10-11, not evidence of implemented functionality.
This revision supersedes earlier catalogue guidance where it differs.

## Read for the current task

1. Read current repository instructions and API development skill. Inspect affected
   source, tests and migrations; preserve existing work and conventions.
2. Always read [layout](references/layout.md).
3. For routes/UX, read [CRUD](references/crud-flows.md).
4. For background work, read [workers](references/celery-flows.md).
5. For persistence, read [models and jobs](references/models-and-jobs.md).
6. Before completion, read [verification/deferred work](references/decisions-and-verification.md).

## Essential boundaries

- Datasource management plus Oracle only. List existing mixed-engine cards;
  ES/Neo4j creation disabled. Do not implement their admin APIs now.
- Services: services/catalog/datasource.py; services/catalog/oracle/api.py and
  tasks.py. Thin Celery wrappers, workers/celery_app.py, no dispatch.py.
- Only datasource business management is engine-agnostic. Connection validation,
  discovery and enrichment are engine-specific. Shared jobs are infrastructure.
- Input is an authorized environment reference, not credentials. Never read .env
  for documentation, expose DSNs/errors, or modify source records/DDL.
- Structure unlocks browsing; metadata curation precedes LLM descriptions. Initial
  descriptions save automatically; explicit regeneration returns unsaved proposals.
- Assume initial enrichment completes before admin editing. No initial-generation
  concurrent-edit/provenance system. Later refresh preserves existing descriptions;
  explicit regeneration is the replacement path.
- Editor label is Unsaved changes. One table editing session across both tabs.
- Async generation: POST/202 + job ID + short polling; no new SSE endpoint.
- Datatype statistics are DEFERRED. Add interface/tests with synthetic fixtures,
  not speculative profilers, sampling queries or fake collection success.
- No version history, audit UI, deletion flows, query-library tasks or chat redesign.
  Preserve actual migration history; prototype one-file resets do not apply.

## Delivery

Reconcile contracts with current code instead of recreating existing mechanisms.
Report changed contracts, tests and deferred integration honestly. Loading a skill
does not authorize live migrations, infrastructure installation, deployment, Git
publication or merging beyond the user's current request.
