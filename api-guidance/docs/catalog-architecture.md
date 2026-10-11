# ChatQL catalogue architecture — target design

Status: design/implementation guidance, 2026-10-11. This document does not assert
that catalogue APIs or Celery are installed or running. Current implementation
must be described separately from source inspection in the API README.

## Purpose

Provide admin-managed datasource onboarding and metadata curation for existing
query workflows. A datasource is the user-selectable query abstraction; Oracle
databases, Elasticsearch targets and Neo4j databases attach beneath it. Editing
the catalogue never alters physical source schemas or business records.

## Components

```text
Admin UI -> authenticated BFF -> catalogue HTTP routes
                                  |
                                  v
                         catalogue service api.py
                          /                    \
               application SQLModel DB     committed pending intent
                                                |
                                                v
                                          Celery broker
                                                |
                                                v
                                  worker / thin task wrapper
                                                |
                                                v
                                    catalogue service tasks.py
                                      /                   \
                           source engine capability    short DB writes

Saved catalogue -> explicit runtime integration -> existing query/LangGraph flow
```

The BFF's identity/entitlement transport must be verified in current code.
Catalogue routes are not a replacement login system. Distinct API processes and
workers own their sessions. LangGraph checkpoints and persisted chat events have
different purposes and do not become catalogue job-state storage.

## Ownership and naming

Shared datasource service: `app/services/catalog/datasource.py`.
Each engine: `app/services/catalog/<engine>/api.py` and `tasks.py`.
Actual routes: `app/api/v1/catalog/<engine>.py`.
API contracts: `app/schemas/catalog/<engine>.py`.
Celery wrappers: `app/tasks/catalog/<engine>.py`.
Celery setup: `app/workers/celery_app.py`. No initial dispatch.py is required.

Service api.py is business logic used by HTTP, not a route file. Service tasks.py
is background business logic, not decorated Celery tasks. Wrappers register the
task, map retryable failures and schedule continuation. Engines own technology
access; services own application persistence and policy.

## Oracle experience

1. Create datasource on one page; later edit its description inline.
2. Add database using an authorized environment-reference name, validate, select
   exact permitted database, review and submit.
3. Persist attachment and job intent; discover structure, curate approved metadata,
   then generate table/column descriptions, schema summaries and database summary.
4. Show Connectivity > Schema > Metadata independently. Structure completion unlocks
   browsing before enrichment finishes; retain prior catalogue during later failures.
5. Ready explorer: datasource -> database -> schema/user -> table/view. Database
   and schema descriptions edit inline. Table Overview edits description only;
  column cards show read-only facts and an independently editable description.

## Async descriptions and scheduling

Explicit generation accepts optional context, returns 202/job ID, executes in Celery
and is polled with short requests. Results are proposals, not automatic catalogue
updates. Individual Save and atomic Save all changed columns persist edits. One table
editing session spans Overview/Columns; guard navigation with Stay/Discard and leave.
Use Unsaved changes for all edited text. No new SSE or multi-table draft cache.
One operational job store holds expiring results, ownership and recoverable intent;
not a catalogue history system. See the models/job reference before adding fields.

Beat scans each minute; connectivity daily; schema/metadata Off/24h/7d/30d. Trigger
timestamps are accepted requests; results timestamps advance only at final success.
Datatype statistics are explicitly deferred. Implement interfaces/tests now, not
unapproved scans, sampling, distributions or placeholder collection success.

## Runtime integration

A catalogue record is not automatically a working chat datasource. Implementation
must connect saved configuration to existing registry/profile/engine resolution,
make metadata available to query generation and handle cache updates across all
API processes. Preserve existing chat URLs, SSE contracts, ownership and session
boundaries unless a separate change explicitly authorizes their migration.

## Authoritative detailed references

- [Catalogue skill](../.github/skills/chatql-catalog-development/SKILL.md)
- [Files and service boundaries](../.github/skills/chatql-catalog-development/references/layout.md)
- [CRUD and UI contracts](../.github/skills/chatql-catalog-development/references/crud-flows.md)
- [Workers, retries and recovery](../.github/skills/chatql-catalog-development/references/celery-flows.md)
- [Open decisions and verification](../.github/skills/chatql-catalog-development/references/decisions-and-verification.md)
- [Models and operational jobs](../.github/skills/chatql-catalog-development/references/models-and-jobs.md)

No broker/product choice, operational-state migration, deletion policy or current
runtime capability should be inferred from this target diagram. Resolve the open
decisions before the affected implementation work.
