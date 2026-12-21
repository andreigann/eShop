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
- /feature-development: supervised user-visible functionality or behavior change with human approval gates.
- /autonomous-feature-development: bounded feature requests using native dynamic orchestration, independent agent gates, and bounded remediation.
- /bug-fix: an existing behavior is incorrect; triage and root-cause analysis are required.
- /refactoring: internal structure changes while externally observable behavior must remain stable.
- /architecture-change: material changes to service boundaries, contracts, data ownership, runtime topology, or system-wide architectural decisions.

Do not use Refactoring to smuggle in new behavior. If a refactor requires behavior changes, route those requirements through Feature Development. An architecture-change workflow is required for material architectural decisions even when implementation tasks include code changes.

## Workflow governance
- Read the matching workflow definition under .claude/workflows/ before execution.
- Initialize state through python3 .claude/scripts/workflow.py init --workflow <workflow-name> --id <id> --title "<title>".
- Persist work and evidence under .claude/work-items/<work-item-id>/.
- Advance workflow states only through python3 .claude/scripts/workflow.py. Never edit workflow.json by hand.
- In the supervised workflows, obtain explicit human approval at every documented approval state. In autonomous-feature-development, use only its independent agent validators; stop for human input when policy or material ambiguity requires it. A generated artifact, prior general authorization, silence, or passing tests is not approval for a later gate.
- QA, code review, and security review must be evidence-based and independent where specified.
- A failed validation/review gate returns work to implementation and invalidates stale downstream evidence.
- Reviewers must not implement fixes or approve their own work.

## Repository validation commands
Use the README as source of truth. Common documented commands include:
- dotnet test --solution eShop.Web.slnf
- npm ci
- npx playwright install chromium
- npm run test:e2e

Run only checks relevant to the change. Playwright requires a working container runtime because it starts the Aspire AppHost.
