# Catalogue implementation handoff — 11 October 2026

Use this extracted package as the approved target-design reference for datasource
management and Oracle catalogue work. Statistics policy per data type will follow;
do not design or run speculative profilers/sampling queries now.

## First pass: integrate guidance and report the source gap

1. Inspect dvh-chatql-api root, branch/status, current instructions and existing skills.
   Do not read .env/credential values. Preserve uncommitted changes; no reset, stash,
   clean, migration, deployment or dependency installation.
2. Read this package's .github/skills/chatql-catalog-development/SKILL.md and references.
   Reconcile against app/db/models.py, route composition, source adapters, auth/session
   handling, workers and current tests. Distinguish implemented vs planned.
3. Integrate the catalogue skill and docs into matching repository-relative paths.
   Review existing files first; preserve unrelated instructions. Add a short pointer
   in existing API instructions/skill where appropriate. Keep architecture README
   current-vs-planned sections distinct. Don't copy this handoff into permanent guidance.
4. Work on a feature branch based on develop, not on develop itself. Inspect any existing
   catalogue branch/worktree before reusing. If the working tree is dirty, report the
   conflicting paths and propose an isolated worktree; do not move or discard user work.
5. Return a concise gap/implementation plan, file list, model changes and dependency
   decisions. Wait for confirmation of that plan before large application edits.

## Implementation scope after plan confirmation

- Datasource CRUD subset, Oracle connection/onboarding/read/edit endpoints and job APIs
  as specified in the skill. Additive changes; preserve current chat/runtime URLs.
- Minimal model deltas and one operational job store (or verified equivalent), not
  catalogue run-history/version tables. Preserve Alembic history; draft migrations only.
- Service api.py/tasks.py, thin Celery wrappers, celery_app.py, bounded/recoverable jobs.
- Metadata curation interface first. Datatype metric definitions intentionally deferred.
  No fake successful curation to unlock descriptions; use synthetic fixtures in tests.
- Contextual description generation after curated metadata; explicit regeneration
  returns proposals, Save persists them; no new SSE stream.
- No initial-enrichment/edit-race features. Editing starts after full initial catalogue.
- Current UX assets under ux/datasource and ux/oracle-explorer supersede older designs.
  No audit UI, datasource readiness, multi-table draft manager or source mutation.

## Completion / publication

Report branch/base, changed paths, exact tests and unverified work. Do not push/PR/merge
the application repository or run live upgrades/downgrades until explicitly requested.
Do not clone/download other repositories or request credentials as part of this handoff.
The user supplies this package locally through the existing browser workflow.
