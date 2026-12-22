---
name: architecture-change
description: Run the governed architecture decision and migration workflow with a human-approved ADR, migration plan, validation and independent reviews.
disable-model-invocation: true
---

# Architecture Change

Use .claude/workflows/architecture-change.md as the source of truth.

1. Initialize with python3 .claude/scripts/workflow.py init --workflow architecture-change --id <id> --title "<decision title>", then register the primary workspace with python3 .claude/scripts/workspace.py init --id <id> --path "$PWD".
2. Inspect Git status and the affected eShop services, contracts, Aspire topology, data ownership, security boundaries and operations.
3. Have solution-architect produce architecture-assessment.md, then architecture.md and adr.md.
4. Present both design artifacts and stop for explicit human approval. The state manager binds approval to both document hashes.
5. Have planner create plan.md covering migration phases, compatibility, deployment order, observability, cutover and rollback. Stop for explicit plan approval.
6. Implement only the approved plan. Parallelize only migration/code tasks with disjoint ownership and no uncommitted dependencies, using parallel-dotnet-engineer in native worktrees. Pass the approved ADR/design/plan context explicitly; register, review, export, and integrate accepted patches into the primary workspace with .claude/scripts/workspace.py before validation or independent reviews. Do not run shared-environment migrations or deployment without separate authorization.
7. Run validation, security review and code review with independent agents. A failed gate returns to implementation and resets stale evidence.
8. Produce final-report.md with evidence and residual risks; stop for explicit human release approval.

Never silently change an accepted ADR, manually edit workflow.json, or infer release authorization from workflow completion.
