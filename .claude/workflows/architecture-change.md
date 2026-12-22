# Architecture Change Workflow

## Objective
Make a material architectural decision explicit, reviewable, and migratable, with an approved ADR and a safe implementation/rollout plan.

## Workspace policy

Architecture assessment, ADR, migration plan, approvals, and workflow evidence are authoritative only in the primary workspace. Implementation is serial by default. Parallelize only migration/code tasks that are independent, have disjoint ownership, and can start from the same clean primary HEAD. Use parallel-dotnet-engineer in native isolated worktrees and pass the approved ADR, architecture, migration plan excerpt, and required context explicitly. Register, review, export, and integrate accepted patches into the primary workspace with .claude/scripts/workspace.py. Run validation, security review, and code review only after integration, against the same combined primary diff and approved ADR. See .claude/rules/workspaces.md and /workspace-management.

## Lifecycle
INTAKE -> ARCHITECTURE_ASSESSMENT -> ADR_DRAFT -> ARCHITECTURE_APPROVAL -> MIGRATION_PLANNING -> PLAN_APPROVAL -> IMPLEMENTATION -> VALIDATION -> SECURITY_REVIEW -> CODE_REVIEW -> FINAL_APPROVAL -> COMPLETED.

## Phase contracts
1. INTAKE: capture the architectural driver, constraints, affected systems, and decision deadline.
2. ARCHITECTURE_ASSESSMENT: solution-architect creates architecture-assessment.md based on repository evidence, service ownership, dependencies, alternatives, contracts, operations, security, and migration concerns.
3. ADR_DRAFT: solution-architect writes architecture.md and adr.md. The ADR must clearly state status, context, decision, alternatives, and consequences.
4. ARCHITECTURE_APPROVAL: human explicitly approves both architecture.md and adr.md. Approval is bound to the content hashes of both documents.
5. MIGRATION_PLANNING: planner creates plan.md with phased migration, compatibility, cutover, observability, backfill, rollback, and validation.
6. PLAN_APPROVAL: human explicitly approves the migration plan and rollout risks.
7. IMPLEMENTATION: dotnet-engineer implements only the approved architecture and migration plan. Shared-environment migrations/deployments require separate authorization.
8. VALIDATION: qa-engineer validates contracts, integration, compatibility, migration correctness in safe environments, and operational behavior.
9. SECURITY_REVIEW: independent security reviewer assesses changed trust boundaries, identity, data flow, secrets, and infrastructure exposure.
10. CODE_REVIEW: independent reviewer assesses implementation correctness and conformance to the approved ADR and migration plan.
11. FINAL_APPROVAL: human reviews all evidence, migration/rollback readiness, and residual risks.
12. COMPLETED: publish the decision and delivery report. Completion does not imply merge or deployment.

## Gate behavior
Validation, security review, and code review require Result: PASS or Result: FAIL. FAIL returns to IMPLEMENTATION, archives prior gate evidence, resets the reports, and requires rerunning all affected gates.

## Governance
Never silently override an accepted ADR. A material deviation returns to architecture approval. Record superseded decisions explicitly rather than editing history.
