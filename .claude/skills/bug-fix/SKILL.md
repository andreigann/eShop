---
name: bug-fix
description: Run the controlled defect triage, root-cause analysis, fix planning, implementation, regression validation and approval workflow.
disable-model-invocation: true
---

# Bug Fix

Use .claude/workflows/bug-fix.md as the source of truth.

1. Initialize with python3 .claude/scripts/workflow.py init --workflow bug-fix --id <id> --title "<title>" --description "<reported defect>", then register the primary workspace with python3 .claude/scripts/workspace.py init --id <id> --path "$PWD".
2. Inspect Git status and relevant implementation/tests before changing application code.
3. Advance INTAKE -> TRIAGE. Delegate triage and root-cause work to bug-investigator; write triage.md and root-cause.md.
4. Advance to FIX_PLANNING. Ask planner for a minimal fix plan and regression tests; write plan.md.
5. Advance to PLAN_APPROVAL. Present evidence and wait for explicit human approval. Record only the user's decision with approve --stage plan.
6. Implement using dotnet-engineer for serial work. After plan approval, independent corrections may use parallel-dotnet-engineer in separate native worktrees. Pass triage/root-cause/plan context explicitly, register and inspect each worker diff, export and integrate accepted patches with .claude/scripts/workspace.py, then run all gates against the combined primary diff. Do not parallelize overlapping or dependent tasks. Add a regression test that fails before the fix when practical.
7. Execute QA, independent code review, and independent security review in sequence. Record Result: PASS/FAIL with evidence. Any FAIL returns to IMPLEMENTATION; fix and rerun every gate.
8. Produce final-report.md and stop for explicit human release approval.
9. Never use production data, bypass triage, invent a cause, or commit/push/merge/deploy without separate authorization.

Use status and advance for every state transition. Never hand-edit workflow.json.
