# Catalog price-range filtering — supervised walkthrough

> **Reference walkthrough, not a runtime transcript.** This branch contains the completed example implementation and a guide to how the supervised workflow should process it. This repository session did not execute Claude Code's `/feature-development` workflow or its subagents. Do not treat this document as evidence of a Claude Code run or as completed human approval records.

## Example feature

Add optional, inclusive `minPrice` and `maxPrice` query parameters to the Catalog API v2 item-list endpoint:

```http
GET /api/catalog/items?minPrice=89.99&maxPrice=109.99&pageIndex=0&pageSize=20
```

The feature contract is the same as the autonomous example:

1. Each bound is optional and can be used independently.
2. Bounds are inclusive: `Price >= minPrice` and `Price <= maxPrice`.
3. Price filters combine with the existing `name`, `type`, and `brand` filters.
4. Negative bounds and a range where `minPrice > maxPrice` return HTTP 400.
5. The existing response shape, ordering, count semantics, pagination, and v1 list behavior remain unchanged.
6. No schema change, migration, new service, or frontend change is required.

## Replay the supervised workflow

To see the workflow execute rather than read this prepared example, use a **clean worktree** based on `agentic/workflow-foundation`. Do not replay against this demo branch because it already contains the feature.

In a Claude Code session at the repository root, submit:

```text
/feature-development Add inclusive minimum and maximum price filters to the Catalog API v2 item-list endpoint. Support each optional bound independently, combine them with existing name/type/brand filters, reject negative values and minPrice greater than maxPrice with HTTP 400, preserve the v1 contract and existing pagination semantics, and add functional tests.
```

The supervised workflow is intentionally interactive. Inspect each artifact and explicitly approve or reject the following gates; the workflow must stop until you make the decision.

## Lifecycle and what to inspect

| Order | State | Owner | Evidence to inspect | Human checkpoint |
|---|---|---|---|---|
| 1 | INTAKE | Human + orchestrator | `request.md`, repository status and detected projects | Confirm the requested scope |
| 2 | REQUIREMENTS_ANALYSIS | Requirements Analyst | `requirements.md` | — |
| 3 | REQUIREMENTS_APPROVAL | Human | Scope, acceptance criteria, edge cases | Explicit approve/reject |
| 4 | ARCHITECTURE_DESIGN | Solution Architect | `architecture.md` | — |
| 5 | ARCHITECTURE_APPROVAL | Human | API contract, compatibility, query design, alternatives | Explicit approve/reject |
| 6 | PLANNING | Planner | `plan.md` | — |
| 7 | PLAN_APPROVAL | Human | Ordered changes and test strategy | Explicit approve/reject |
| 8 | IMPLEMENTATION | .NET Engineer | `implementation-summary.md` and the code diff | — |
| 9 | TESTING | QA Engineer | `test-results.md` and exact command output | — |
| 10 | CODE_REVIEW | Independent Code Reviewer | `code-review.md` and findings | — |
| 11 | SECURITY_REVIEW | Independent Security Reviewer | `security-review.md` and findings | — |
| 12 | FINAL_APPROVAL | Human | `final-report.md`, validation and residual risks | Explicit final approve/reject |
| 13 | COMPLETED | Orchestrator | Final report and evidence links | Terminal |

A rejected requirements, architecture, or plan gate returns to that authoring phase. A failed test or review returns to implementation; after remediation, testing and both reviews must be repeated. A final rejection returns the work item to implementation. Old PASS evidence must not be reused after a change invalidates it.

## Architecture pattern: supervised orchestration, not choreography

This example follows the repository's **centralized orchestration** model. Claude Code running `/feature-development` coordinates the lifecycle and invokes the relevant specialist agent. The Python CLI validates process state and evidence; it does not choose or invoke agents. The human approver controls progression at the requirements, architecture, plan, and final approval gates.

```text
Human approvals
      |
Claude Code /feature-development coordinator
      +--> Requirements Analyst
      +--> Solution Architect
      +--> Planner
      +--> .NET Engineer -> QA -> Code Review -> Security Review
      |
      v
Python workflow.py: state + evidence validation
      |
      +--> next permitted phase / rework
```

This is **not choreography**: agents do not independently publish/subscribe to lifecycle events or start one another. Each specialist returns its artifact/result to the coordinator; the coordinator checks the gate and asks for human approval where required. `workflow.py` is the state authority, not the agent orchestrator.

Choreography could suit independent, event-driven side tasks, but it is not the control model used for this ordered feature lifecycle.

## Expected design for this feature

The implementation should stay inside the existing Catalog API:

- Extend the v2 `GetAllItems` handler with nullable decimal query parameters `minPrice` and `maxPrice`.
- Keep the v1 route behavior unchanged by having its wrapper call the shared handler with both price bounds unset.
- Reject negative values and inverted ranges with a typed HTTP 400 response.
- Add the price predicates to the existing `IQueryable<CatalogItem>` before both `LongCountAsync` and page retrieval. This ensures `Count` reflects the active filters and avoids filtering an already-paged in-memory collection.
- Preserve the existing `OrderBy(c => c.Name)`, `Skip`, and `Take` behavior.

The implementation and tests in this branch are in:

- `src/Catalog.API/Apis/CatalogApi.cs`
- `tests/Catalog.FunctionalTests/CatalogApiTests.cs`

## Test strategy

The functional tests should cover:

- inclusive lower and upper boundaries;
- minimum-only and maximum-only requests;
- composition with the existing name filter;
- negative minimum and maximum values;
- v1 remains unfiltered by the v2-only query parameters;
- an inverted range.

Run the focused functional suite from the repository root:

```bash
dotnet test tests/Catalog.FunctionalTests/Catalog.FunctionalTests.csproj
```

The Catalog functional-test fixture starts PostgreSQL through Aspire, so a working container runtime is required. The repository's broader CI validation builds and tests the solution:

```bash
dotnet build eShop.Web.slnf
dotnet test --solution eShop.Web.slnf --no-build --no-progress --output detailed
```

**Execution status for this prepared branch:** the source changes and test cases are committed, but this session did not run .NET tests. The execution environment used to prepare the branch has no .NET SDK installed. Treat the results as unverified until the commands or CI run successfully.

## Work-item evidence and approvals

During a real run, inspect `.claude/work-items/<work-item-id>/`:

- `request.md`
- `requirements.md`
- `architecture.md`
- `plan.md`
- `implementation-summary.md`
- `test-results.md`
- `code-review.md`
- `security-review.md`
- `final-report.md`
- `workflow.json` — state transitions and explicit approval records

Useful commands:

```bash
python3 .claude/scripts/workflow.py status --id <work-item-id>
python3 -m unittest discover -s .claude/tests -v
```

Never use an agent's PASS recommendation as a substitute for your own approval at a supervised gate. Completion is not permission to commit, push, merge, or deploy.

## What to compare with the autonomous branch

The feature contract and application/test diff should be identical. Compare the process:

- Supervised mode pauses after requirements, architecture, plan, and final report.
- You inspect and approve each decision before the next phase.
- A rejection or failed review creates an explicit return to an earlier state.
- You retain control over scope and material decisions at each approval boundary.

The autonomous branch uses reviewer agents and bounded retry loops for those validation points instead of routine human approval gates.
