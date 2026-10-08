# ChatQL catalogue architecture — target design

Status: design/implementation guidance, 2026-10-09. This document does not assert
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
3. Persist pending attachment and operation intent; workers discover catalogue,
   process table batches, enrich descriptions/statistics and finalize status.
4. Show independent database readiness in datasource overview. Initial in-progress
   database shows status/timestamps, not partial drill-down.
5. Ready explorer: datasource -> database -> schema/user -> table/view. Database
   and schema descriptions edit inline. Table details edit description/alias/grain;
   column cards show read-only facts and an independently editable description.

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

No broker/product choice, operational-state migration, deletion policy or current
runtime capability should be inferred from this target diagram. Resolve the open
decisions before the affected implementation work.
