---
name: refactoring
description: Execute a behavior-preserving refactoring with explicit baselines, design and plan approvals, regression testing and independent review.
disable-model-invocation: true
---

# Refactoring

Use .claude/workflows/refactoring.md as the source of truth.

1. Initialize with python3 .claude/scripts/workflow.py init --workflow refactoring --id <id> --title "<title>", then register the primary workspace with python3 .claude/scripts/workspace.py init --id <id> --path "$PWD".
2. Inspect Git status, current behavior, callers, interfaces, tests and any available performance baseline.
3. Run baseline assessment with refactoring-architect and produce baseline.md.
4. Produce architecture.md describing a behavior-preserving internal design; stop for explicit design approval.
5. Have planner create reversible, sequenced tasks and tests in plan.md; stop for explicit plan approval.
6. Implement small transformations serially with dotnet-engineer. Parallelize only approved, independent transformations with disjoint file ownership using parallel-dotnet-engineer; pass baseline, design and plan context explicitly. Register, review, export and integrate accepted patches with .claude/scripts/workspace.py before regression testing or independent reviews. Run focused tests during each step.
7. QA must compare behavior against baseline and run regression tests; record performance comparisons only when measured.
8. Obtain independent code and security reviews. A failed gate returns to implementation and invalidates old gate reports.
9. Produce final-report.md and stop for explicit human approval.
10. If desired behavior changes, stop and route that part through Feature Development.

Never edit workflow.json manually or perform unapproved Git/release operations.
