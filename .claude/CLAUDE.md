# Claude Code Instructions — eShop

## Repository facts
- This repository is a .NET 11 e-commerce reference application using a services-based architecture and .NET Aspire.
- The SDK is pinned by `global.json` to 11.0.100 with `latestFeature` roll-forward.
- The main application solution filter is `eShop.Web.slnf`.
- Local orchestration is configured through the root `aspire.config.json`; the application AppHost is `src/eShop.AppHost/eShop.AppHost.csproj`.
- The README documents server tests with `dotnet test --solution eShop.Web.slnf` and browser journeys with Playwright.
- Follow the actual codebase patterns. Do not assume Angular, Clean Architecture, vertical slices, SQL Server, or any other architecture unless the inspected code proves it.

## Non-negotiable working rules
1. Inspect relevant source, tests, project files, and existing conventions before proposing or changing code.
2. Keep changes scoped to the user's request. Do not perform opportunistic upgrades, broad refactors, or unrelated formatting.
3. Preserve the repository's services-based architecture and Aspire application model unless an approved architecture decision says otherwise.
4. Prefer existing libraries and established patterns. Do not add a package without explaining the need and checking whether the platform already provides the capability.
5. For each behavior change, add or update appropriate automated tests. Prefer focused tests before broad test suites.
6. Treat warnings as errors, consistent with the root `Directory.Build.props`.
7. Never invent build commands, test projects, service boundaries, or configuration keys. Verify them in the repository.
8. Do not read, print, commit, or copy secrets. Treat credentials, tokens, certificates, and production data as sensitive.
9. Do not run destructive commands, deploy, publish, push, merge, or change repository settings without explicit user authorization.
10. Do not mark a workflow gate as passed unless its evidence exists and has been checked.

## Workflow governance
- Use `/feature-development` for feature requests that require the complete controlled SDLC.
- The workflow state and evidence are stored under `.claude/work-items/<work-item-id>/`.
- Advance workflow states only through `python3 .claude/scripts/workflow.py`. Do not edit `workflow.json` manually.
- Obtain explicit human approval at requirements, architecture, plan, and final approval gates. A generated artifact is not an approval.
- QA, code review, and security review must be evidence-based. A failed gate returns the work item to implementation.
- Reviewers must be independent of the implementation agent and must not silently rewrite the implementation they are reviewing.

## Repository validation commands
Use the README as the source of truth. Common documented commands include:
- `dotnet test --solution eShop.Web.slnf`
- `npm ci`
- `npx playwright install chromium`
- `npm run test:e2e`

Run only the checks relevant to the change. The Playwright workflow requires a working container runtime because it starts the Aspire AppHost.
