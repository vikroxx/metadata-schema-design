# Delivery scope, deferred decisions and verification

## Agreed

Datasource + Oracle admin flows; engine-specific validation/discovery; services with
api.py/tasks.py; thin Celery wrappers; no dispatch.py. Structure unlocks browsing;
curation precedes descriptions; initial text saves automatically. Explicit regeneration
is asynchronous and reviewed before save. One editing session; individual/atomic bulk
saves; Unsaved changes label. No new SSE. Daily connectivity; optional 24/168/720-hour
schema/metadata refresh. Short status tooltips and timestamp semantics in worker guide.

## Deferred / verify before affected implementation

- Exact statistics per data type: metrics, null/array/LOB semantics, approximate vs
  exact, sampling, query budgets, distributions and low-cardinality values. Do NOT
  invent these from mockup numbers. No new source scanning/sampling until agreed.
- Approved broker, worker OS/deployment, result retention, existing job infrastructure.
- Admin entitlement/identity transport: inspect current dependencies; no invented roles.
- Source identity and duplicate scope across same-name databases/connections.
- Existing cache/retrieval/embedding integration; current metadata store vs runtime.
- Public manual refresh/retry/deletion and source deactivation policy.
- ES/Neo4j admin implementation; current screenshots are not permission to implement.

CatalogJob is the proposed minimal operational store; adopt after current-code check,
or report an existing equivalent. Do not substitute history tables or per-column jobs.
No initial-enrichment concurrent-edit workflow is required: admin editing begins later.
Preserve saved descriptions in later normal refreshes. Multi-admin conflict semantics
should follow the existing repo; don't add version history to solve ordinary conflicts.

## Implementation phases

1. Inspect current branch/status/instructions and catalogue/auth/session/worker code.
2. Integrate guidance, reconcile models/contracts, expose datasource/Oracle read and
   description-edit APIs, tests using synthetic catalogue fixtures.
3. Durable attachment/job acceptance, background structure discovery, scheduling and
   recovery, no live source access during routine unit tests.
4. Async description generation/proposal lifecycle and contextual LLM service adapter,
   using curated fixture data until statistics policy is configured. Keep source calls
   and token-bounded batch behavior testable. No silent stage-complete placeholder.
5. Datatype statistics phase waits for explicit follow-up requirements. UI implementation
   is separate; UX files guide contracts and later frontend work.

## Required tests

| Area | Cases |
|---|---|
| Auth | Missing entitlement, foreign parent/child, another user's job/result |
| CRUD | Immutable/unknown fields, null vs omitted, descriptions, zero entity counts |
| Save all | Wrong-table ID rejects transaction, changed-only writes, individual then bulk |
| Onboarding | Allowlisted refs, safe errors, exact selection, duplicate submission, commit/publish failure |
| Structure | Empty database, views, self/composite FKs, index order, partial scan publication |
| Jobs | Duplicate delivery, attempt fencing, crashed worker, missed dispatch, expiry |
| Generation | >90s mocked work, bounded batches, missing outputs, retry failures, no catalogue write until Save |
| Proposals | Leave/return lookup, per-user results, handled items, dismissal, identical text |
| Time | Trigger vs results dates, fail keeps old results, Off still daily connectivity |
| Runtime | No chat/LangGraph/SSE regression; cache/embedding integration reported honestly |

No package installation, live migration, source sampling, secret inspection or deployment
merely to pass tests. Mock external calls. Oracle-specific migrations/locks/JSON need an
approved isolated Oracle test target; SQLite alone is not equivalent verification.
Report unrun checks, missing deployment choices and deferred statistics explicitly.
