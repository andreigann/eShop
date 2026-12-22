# Bug Fix Workflow

## Objective
Resolve a reproducible defect with a minimal, evidence-based correction and regression protection.

## Workspace policy

All work-item artifacts and workflow state remain in one primary workspace. Implementation is serial in that workspace by default. After plan approval, independent, non-overlapping correction tasks may use the parallel-dotnet-engineer agent in separate native worktrees, provided every worker starts from the same clean primary HEAD and does not depend on uncommitted outputs. Pass the approved triage, root-cause, plan, acceptance, and test context explicitly to each worker. Register and review each patch, then integrate accepted patches into the primary workspace with .claude/scripts/workspace.py. Run reproduction, regression testing, code review, and security review against the integrated primary diff. See .claude/rules/workspaces.md and /workspace-management.

## Lifecycle
INTAKE -> TRIAGE -> ROOT_CAUSE_ANALYSIS -> FIX_PLANNING -> PLAN_APPROVAL -> IMPLEMENTATION -> TESTING -> CODE_REVIEW -> SECURITY_REVIEW -> FINAL_APPROVAL -> COMPLETED.

## Phase contracts
1. INTAKE: capture the reporter's exact symptom, expected behavior, environment/version, and available evidence in request.md.
2. TRIAGE: bug-investigator produces triage.md with impact, severity rationale, reproducibility, workaround, affected boundaries, and unknowns. Do not elevate severity without impact evidence.
3. ROOT_CAUSE_ANALYSIS: bug-investigator produces root-cause.md with a reproducible case, causal chain, fault location, contributing factors, and a regression strategy. A hypothesis is not a confirmed root cause.
4. FIX_PLANNING: planner creates plan.md for the smallest safe correction, tests, and rollback.
5. PLAN_APPROVAL: human explicitly approves the diagnosis-driven fix plan. Rejection returns to FIX_PLANNING and invalidates downstream work.
6. IMPLEMENTATION: dotnet-engineer implements only the approved correction and regression tests. Scope or cause changes require revisiting analysis/approval.
7. TESTING: qa-engineer reproduces the original defect before/after, runs regression and adjacent tests, and records evidence in test-results.md.
8. CODE_REVIEW: independent reviewer checks correctness, regressions, and whether the fix addresses the proven cause.
9. SECURITY_REVIEW: independent security review assesses security implications introduced or exposed by the fix.
10. FINAL_APPROVAL: human reviews evidence, residual risk, and release notes.
11. COMPLETED: report the fix and validation. Completion does not imply merge or deployment.

## Gate behavior
Testing, code review, and security review must report Result: PASS or Result: FAIL. FAIL returns to IMPLEMENTATION, archives old gate evidence, and resets downstream reports. Re-run every gate after remediation.

## Safety
Do not use production access, customer data, or destructive diagnostics. Do not commit, push, merge, or deploy without separate authorization.
