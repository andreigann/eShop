# Catalog price-range filtering — autonomous walkthrough

> **Reference walkthrough, not a runtime transcript.** This branch contains the completed example implementation and a guide to how the autonomous workflow should process it. This repository session did not execute Claude Code's native dynamic workflow or its subagents. Do not treat this document as evidence of a live autonomous run or of passed runtime gates.

## Example feature

Add optional, inclusive `minPrice` and `maxPrice` query parameters to the Catalog API v2 item-list endpoint:

```http
GET /api/catalog/items?minPrice=89.99&maxPrice=109.99&pageIndex=0&pageSize=20
```

The feature contract is identical to the supervised example:

1. Each bound is optional and can be used independently.
2. Bounds are inclusive: `Price >= minPrice` and `Price <= maxPrice`.
3. Price filters combine with the existing `name`, `type`, and `brand` filters.
4. Negative bounds and a range where `minPrice > maxPrice` return HTTP 400.
5. The existing response shape, ordering, count semantics, pagination, and v1 list behavior remain unchanged.
6. No schema change, migration, new service, or frontend change is required.

## Replay the autonomous workflow

To observe an actual runtime execution, use a **clean worktree** based on `agentic/autonomous-orchestration-engine`. Do not replay against this demo branch because it already contains the feature. When started on the framework branch, the workflow operator should create a local `feature/<work-item-id>` branch; the workflow itself does not push it.

In a Claude Code session at the repository root, submit:

```text
/autonomous-feature-development Add inclusive minimum and maximum price filters to the Catalog API v2 item-list endpoint. Support each optional bound independently, combine them with existing name/type/brand filters, reject negative values and minPrice greater than maxPrice with HTTP 400, preserve the v1 contract and existing pagination semantics, and add functional tests.
```

The autonomous workflow runs bounded author/reviewer and implementation/review loops. It does not pause for routine human approvals. It must still stop with a specific BLOCKED result when the request requires an unresolved material product, privacy, authorization, compatibility, data-retention, or architecture decision.

## Lifecycle and agents

| Order | State | Owner | Evidence / transition |
|---|---|---|---|
| 1 | INTAKE | workflow-operator | Clean-tree preflight, request classification, work-item initialization |
| 2 | REQUIREMENTS_ANALYSIS | requirements-analyst | Writes `requirements.md` |
| 3 | REQUIREMENTS_VALIDATION | requirements-reviewer | PASS → architecture; FAIL → requirements rework |
| 4 | ARCHITECTURE_DESIGN | solution-architect | Writes `architecture.md` from repository evidence |
| 5 | ARCHITECTURE_VALIDATION | architecture-reviewer | PASS → planning; FAIL → architecture rework |
| 6 | PLANNING | planner | Writes `plan.md` |
| 7 | PLAN_VALIDATION | plan-reviewer | PASS → implementation; FAIL → planning rework |
| 8 | IMPLEMENTATION | dotnet-engineer | Implements the plan and writes `implementation-summary.md` |
| 9 | TESTING | qa-engineer | PASS → code review; FAIL → implementation |
| 10 | CODE_REVIEW | code-reviewer | PASS → security review; FAIL → implementation |
| 11 | SECURITY_REVIEW | security-reviewer | PASS → final audit; FAIL → implementation |
| 12 | FINAL_AUDIT | workflow-operator + delivery-auditor | Independent evidence audit; PASS → completed; FAIL → implementation |
| 13 | COMPLETED | Orchestrator | Terminal; no commit, push, PR, merge, or deployment |

The Python workflow engine is the state/evidence authority. A reviewer returning PASS is not sufficient by itself: the required artifact must exist and the state engine must accept it.

## Architecture pattern: autonomous orchestration, not choreography

This example follows the repository's **centralized orchestration** model. Claude Code's Dynamic Workflow coordinator (`autonomous-feature-development.js`) chooses and invokes specialist agents, checks their structured results, and decides whether to advance, retry, or return BLOCKED. The Python CLI (`workflow.py`) is the deterministic state/evidence authority, not the agent orchestrator.

```text
Dynamic Workflow coordinator
      | invokes / sequences
      v
Requirements / Architecture / Plan author + reviewer agents
      |
Implementation -> QA -> Code Review -> Security Review -> Delivery Audit
      | structured results
      v
Dynamic Workflow coordinator
      | validates state through
      v
Python workflow.py
      +--> next phase
      +--> bounded retry / remediation
      +--> BLOCKED
```

This is **not choreography**: the agents do not independently subscribe to events and trigger the next agent. Agent outputs return to the Dynamic Workflow coordinator, which owns ordering and retry policy. There is no peer-to-peer agent event bus or distributed state-transition ownership.

Compared with the supervised example, the control pattern stays centralized; only the coordinator runtime and governance differ. Autonomous mode uses independent reviewer agents and bounded retries instead of routine human approval gates. Material unresolved decisions still stop the run for human input.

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

## Monitoring, retries, and recovery

During a real run, monitor Claude Code with `/workflows` and inspect the durable work item:

```bash
python3 .claude/scripts/workflow.py status --id <work-item-id>
```

Inspect `.claude/work-items/<work-item-id>/` for the request, requirements, architecture, plan, implementation summary, test results, code review, security review, final report, and `workflow.json`. Failed gate evidence is archived under `evidence-history/`; stale downstream reports are reset before another attempt.

The author/reviewer loops for requirements, architecture, and planning are bounded to three attempts. The implementation/test/review loop is bounded to three rounds. If the run returns BLOCKED after exhausting retries or encountering an unresolved decision, it does not resume automatically by invoking the same slash command again. Inspect the work item, resolve the blocker, and continue manually from the owning phase with the appropriate specialist agent, or create a new work item referencing the previous one.

The dynamic workflow can be paused/resumed through `/workflows` while the run is still active in the same Claude Code session; this is different from a completed BLOCKED invocation.

## What to compare with the supervised branch

The feature contract and application/test diff should be identical. Compare the process:

- Autonomous mode uses independent reviewer agents for requirements, architecture, plan, code, security, and final evidence.
- There are no routine human approval records between those phases.
- Validation failures route back to the authoring or implementation phase, with prior evidence archived and bounded retries.
- Material unresolved decisions produce BLOCKED rather than an invented assumption.
- Completion means the process gates passed; it does not authorize commit, push, merge, or deployment.

The supervised branch pauses at the requirements, architecture, plan, and final approval gates so you can inspect and decide before proceeding.
