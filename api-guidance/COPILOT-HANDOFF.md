# API documentation and skill integration task

This is a user-requested documentation-only change to `dvh-chatql-api`. Do not
implement catalogue endpoints, workers, models, migrations or UI code. Do not
change deployment configuration, dependencies, authentication or source data.

## Source package

This folder is `api-guidance` in the separate design repository
`https://github.com/vikroxx/metadata-schema-design`. The user downloads the package
through Chrome without GitHub login and supplies its local extracted path. Use
that downloaded package as the source. Do not clone this public repository, run
programmatic downloads from it, request tokens, or initiate GitHub login. Only
PNC repositories may be cloned in the workstation environment. If the downloaded
package is missing, ask for its local path and stop the import step.

## Branch safety

1. Inspect API repo root, remote, current branch, status and repo instructions.
   Do not print secret-bearing remote URLs/config values. Preserve all user work.
2. Fetch the API origin's develop ref. Create a new branch
   `docs/catalog-architecture-skills` from `origin/develop`, not from an unrelated
   current branch. Do not reset/clean/stash user work without approval. If the
   current checkout is dirty, prefer an isolated sibling worktree on the new
   branch, following repo permissions. If the requested branch already exists,
   inspect it and report before reusing/overwriting it.
3. Report the selected branch and develop base SHA. Use the same branch throughout.

## Files to integrate

- Copy the package `.github/skills/chatql-catalog-development/` into the API repo
  at the same path. Review an existing destination before changing it; do not
  blindly overwrite unrelated edits.
- Copy `docs/catalog-architecture.md` into API `docs/catalog-architecture.md`.
- Read the existing `.github/instructions/chatql-api.instructions.md` and
  `.github/skills/chatql-api-development/SKILL.md` completely. Add a concise link
  directing catalogue work to the new skill; preserve their general API/chat,
  identity, ownership, transaction, migration and safety guidance. Reconcile any
  older flat engine-service layout with the agreed engine folders api.py/tasks.py.
- Update API README from current source inspection. Preserve useful setup,
  troubleshooting and existing documentation rather than replacing it wholesale.
  Link the target-design document and skill with repository-relative links.
- Do not copy this temporary handoff file, external design images or ZIP into the
  API repo unless there is a concrete documentation need. Keep the diff small.

## README architecture verification

Inspect current README, app/main.py, app/api/router.py, app/api/deps.py,
app/db/session.py, app/db/models.py, app/services, app/datasources, app/engines,
app/shared/chat_context.py, migrations/env.py, tests/config and relevant callers.
Use exact current paths/symbols. Do not read .env/credentials or execute live
source/database requests. No package installation or migrations for this task.

README should concisely explain the API entrypoint/lifecycle, route composition,
trusted BFF/service auth and end-user identity boundaries, datasource-specific
runtime services, Oracle/ES/Neo4j engine capabilities, LangGraph/SSE flow,
SQLModel chat/catalogue persistence, worker-owned event sessions versus checkpoint
pool, and migration/test entrypoints. Verify each current-behavior claim against
source. If not verified, mark it unknown rather than repeat old notes as fact.

Separate an implemented/current architecture section from the planned catalogue
and Celery section. Do not label UI mockups or this package as deployed features.
No claim that all health endpoints are public based solely on router prefixes.
No invented BFF entitlement header or assumed arbitrary-datasource support.
If current source differs from the plan, document the distinction; do not change
the application code to force agreement. Preserve unresolved decisions explicitly.

## Validation and publication

Validate Markdown links, frontmatter, file paths and whitespace; inspect the diff
for accidental source/secret changes and contradiction between the two skills.
Run existing offline documentation checks if available; report checks honestly.
Do not run source-connected integration tests for a documentation-only update.

Commit only intended documentation/instruction/skill files on the new branch.
Push that branch to the verified API origin. Open a PR with base `develop` titled
`docs: define catalogue architecture and development skill`. Describe current-vs-
planned separation, approved layout, open decisions and checks performed. Do not
merge it, force-push, or alter branch protections. If PR creation is unavailable,
return the pushed branch and exact blocker; do not claim a PR exists.

Return a concise summary: branch, develop base SHA, commit, changed files, checks,
PR URL (if created), unresolved decisions and any access limitations. Never stage
the whole worktree indiscriminately or include unrelated edits.
