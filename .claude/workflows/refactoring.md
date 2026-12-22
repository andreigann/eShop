# Refactoring Workflow

## Objective
Improve maintainability, modularity, or performance while preserving the agreed external behavior and compatibility contract.

## Workspace policy

Keep the baseline, behavior invariants, architecture, plan, workflow state, and final evidence in one primary workspace. Refactoring is serial by default. Parallelize only approved transformations with disjoint file ownership and no dependency on another worker's uncommitted edits; use parallel-dotnet-engineer in separate native worktrees and pass baseline.md, architecture.md, and the relevant plan excerpt explicitly. Register, inspect, export, and integrate patches into the primary workspace with .claude/scripts/workspace.py. Run regression/performance comparisons and both independent reviews against the integrated primary diff. See .claude/rules/workspaces.md and /workspace-management.

## Lifecycle
INTAKE -> BASELINE_ASSESSMENT -> REFACTOR_DESIGN -> DESIGN_APPROVAL -> PLANNING -> PLAN_APPROVAL -> IMPLEMENTATION -> REGRESSION_TESTING -> CODE_REVIEW -> SECURITY_REVIEW -> FINAL_APPROVAL -> COMPLETED.

## Phase contracts
1. INTAKE: capture the refactoring motivation, target boundaries, desired improvement, and non-goals.
2. BASELINE_ASSESSMENT: refactoring-architect creates baseline.md with current observable behavior, test results, dependency/coupling observations, available performance measures, and regression risks.
3. REFACTOR_DESIGN: refactoring-architect creates architecture.md with the target structure, invariants, alternatives, staged transformations, and rollback points.
4. DESIGN_APPROVAL: human explicitly approves the behavior-preserving design. Any intended behavior change must be split into a separate feature or explicitly added to scope.
5. PLANNING: planner creates small, reversible steps in plan.md, each with tests and acceptance criteria.
6. PLAN_APPROVAL: human explicitly approves sequencing, tests, and rollback strategy.
7. IMPLEMENTATION: dotnet-engineer executes only the approved transformations. Keep each change small and run focused tests as the refactor progresses.
8. REGRESSION_TESTING: qa-engineer compares post-change behavior with the baseline, runs characterization/regression tests, and compares performance measurements when available.
9. CODE_REVIEW: independent reviewer checks behavior preservation, complexity, abstraction quality, compatibility, and tests.
10. SECURITY_REVIEW: independent security reviewer examines changed trust boundaries, data flow, and configuration.
11. FINAL_APPROVAL: human reviews evidence, residual differences, and whether the stated maintainability objective was achieved.
12. COMPLETED: report actual improvement and any remaining debt. Completion does not imply merge or deployment.

## Gate behavior
Regression testing, code review, and security review require Result: PASS or Result: FAIL. FAIL returns to IMPLEMENTATION, archives earlier gate reports, resets them, and requires all affected gates to run again.

## Non-negotiable invariant
Do not silently change externally observable behavior. If a behavior change is needed, stop and route it through Feature Development.
