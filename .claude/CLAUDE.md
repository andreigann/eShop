# Claude Code Instructions — eShop

## Repository facts
- This repository is a .NET 11 e-commerce reference application using a services-based architecture and .NET Aspire.
- The SDK is pinned by global.json to 11.0.100 with latestFeature roll-forward.
- The main application solution filter is eShop.Web.slnf.
- Local orchestration is configured through the root aspire.config.json; the application AppHost is src/eShop.AppHost/eShop.AppHost.csproj.
- The README documents server tests with dotnet test --solution eShop.Web.slnf and browser journeys with Playwright.
- Follow actual codebase patterns. Do not assume Angular, Clean Architecture, vertical slices, SQL Server, or any other architecture unless inspected source proves it.

## Non-negotiable working rules
1. Inspect relevant source, tests, project files, and existing conventions before proposing or changing code.
2. Keep changes scoped to the user's request. Do not perform opportunistic upgrades, broad refactors, or unrelated formatting.
3. Preserve the repository's services-based architecture and Aspire application model unless an approved architecture decision says otherwise.
4. Prefer existing libraries and established patterns. Do not add a package without explaining the need and checking whether the platform already provides the capability.
5. For each behavior change, add or update appropriate automated tests. Prefer focused tests before broad test suites.
6. Treat warnings as errors, consistent with root Directory.Build.props.
7. Never invent build commands, test projects, service boundaries, or configuration keys. Verify them in the repository.
8. Do not read, print, commit, or copy secrets. Treat credentials, tokens, certificates, and production data as sensitive.
9. Do not run destructive commands, deploy, publish, push, merge, or change repository settings without explicit user authorization.
10. Do not mark a workflow gate as passed unless its evidence exists and has been checked.

## Workflow selection
Choose the workflow that matches the user's requested change:
- /feature-development: user-visible functionality or behavior change.
- /bug-fix: an existing behavior is incorrect; triage and root-cause analysis are required.
- /refactoring: internal structure changes while externally observable behavior must remain stable.
- /architecture-change: material changes to service boundaries, contracts, data ownership, runtime topology, or system-wide architectural decisions.

Do not use Refactoring to smuggle in new behavior. If a refactor requires behavior changes, route those requirements through Feature Development. An architecture-change workflow is required for material architectural decisions even when implementation tasks include code changes.

## Workflow governance
- Read the matching workflow definition under .claude/workflows/ before execution.
- Initialize state through python3 .claude/scripts/workflow.py init --workflow <workflow-name> --id <id> --title "<title>".
- Persist work and evidence under .claude/work-items/<work-item-id>/.
- Advance workflow states only through python3 .claude/scripts/workflow.py. Never edit workflow.json by hand.
- Obtain explicit human approval at every documented approval state. A generated artifact, prior general authorization, silence, or passing tests is not approval for a later gate.
- QA, code review, and security review must be evidence-based and independent where specified.
- A failed validation/review gate returns work to implementation and invalidates stale downstream evidence.
- Reviewers must not implement fixes or approve their own work.

## Workspace isolation
- Keep one primary workflow workspace per work item. It owns all requirements, design, plan, approval, workflow, implementation, test, review, and final-report artifacts.
- Initialize its workspace registry after creating the work item: python3 .claude/scripts/workspace.py init --id <id> --path "$PWD".
- Use the existing feature worktree as primary, or start Claude Code with claude --worktree <work-item-id> when the entire work item needs isolation from the developer checkout.
- Parallel implementation is optional and limited to independent, non-overlapping tasks after plan approval. Use parallel-dotnet-engineer, which has native isolation: worktree. Keep analysts, architects, planners, QA, and reviewers in the primary workspace.
- Project settings set worktree.baseRef=head so isolated workers derive from the active primary HEAD. Do not assign workers from a dirty code baseline or when their tasks depend on other workers' uncommitted changes. Pass approved artifact excerpts explicitly; do not assume generated work-item files exist in isolated worktrees.
- Register each returned worker worktree, capture its diff, inspect and export the patch, and integrate it using .claude/scripts/workspace.py. Run QA and both independent reviews only after all accepted patches are integrated in the primary workspace.
- Read .claude/rules/workspaces.md and use /workspace-management for the complete registration and integration procedure. The workspace CLI does not create, remove, commit, push, merge, or deploy. Existing authorization rules still apply.

## Repository validation commands
Use the README as source of truth. Common documented commands include:
- dotnet test --solution eShop.Web.slnf
- npm ci
- npx playwright install chromium
- npm run test:e2e

Run only checks relevant to the change. Playwright requires a working container runtime because it starts the Aspire AppHost.
