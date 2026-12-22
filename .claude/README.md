# Agentic Development for eShop

This directory contains the repository's Claude Code configuration and workflow-driven SDLC framework. Keep agent definitions, skills, rules, workflow definitions, templates, scripts, registries, tests, and generated work-item records inside this directory.

## Workflow selection

| Request type | Skill | Purpose |
|---|---|---|
| New or changed user-visible behavior | /feature-development | Requirements, architecture, plan, implementation and validation |
| Existing behavior is wrong | /bug-fix | Triage, reproduction, root-cause analysis, minimal correction and regression |
| Internal structure changes without behavior change | /refactoring | Baseline, behavior-preserving design, incremental refactor and regression |
| Material service/system architecture decision | /architecture-change | Architecture assessment, ADR, migration plan and rollout validation |

Do not use a refactoring to introduce new behavior. Route behavior changes through feature development. Use architecture-change when service boundaries, contracts, data ownership, runtime topology, or system-wide decisions materially change.

## Execution architecture

The supervised feature workflow uses centralized **orchestration**: Claude Code running `/feature-development` coordinates specialist agents and phase order; the human controls progression at approval gates. `.claude/scripts/workflow.py` is the deterministic state/evidence authority, not the agent orchestrator. Agents return results to the coordinator; they do not trigger peers through an event bus. This is not choreography.

## Workspace execution model

Each work item has one primary workflow workspace, optionally created with Claude Code's native worktree support:

    claude --worktree <work-item-id>

An existing linked feature worktree can also be the primary workspace. Requirements, architecture, plan, approvals, workflow state, and final evidence stay in the primary workspace.

Independent implementation tasks may use the isolated parallel-dotnet-engineer agent. Its native worktree is based on the active local HEAD because .claude/settings.json sets worktree.baseRef to head. Analysis, architecture, planning, QA, and review agents remain in the primary workspace. Do not parallelize tasks that overlap, depend on uncommitted changes, or require a shared working baseline.

After creating a work item, initialize its workspace registry:

    python3 .claude/scripts/workspace.py init --id <work-item-id> --path "$PWD"

The /workspace-management skill documents worker registration, hand-off, patch export, hash verification, and integration. The workspace CLI does not create or remove worktrees, and it never commits or pushes. Worktree directories are ignored by Git through the root .gitignore.

## Quick start

From the repository root, start Claude Code and invoke the matching skill, for example:

    /feature-development Add product wishlist functionality
    /bug-fix Basket total is incorrect when a discount is applied
    /refactoring Reduce duplication in catalog query handlers without changing behavior
    /architecture-change Introduce a new service boundary for pricing

## Tutorials

- [Feature development tutorial](tutorials/feature-development.md) — end-to-end guide covering phases, artifacts, approvals, CLI usage, and rework behavior.
- [Catalog price-filter example](tutorials/examples/catalog-price-filter.md) — guided example of the same feature through the supervised approval gates.
- [Catalog price-filter work item](work-items/catalog-price-range-reference/) — retrospective reference snapshot; the workflow and agents were not run.

## Components

| Directory | Purpose |
|---|---|
| agents/ | Specialized Claude Code subagents |
| skills/ | Invocable workflows and reusable engineering procedures |
| rules/ | Engineering constraints |
| workflows/ | Canonical process definitions and gate criteria |
| templates/ | Standardized work-item artifacts |
| scripts/ | Deterministic workflow state, approval CLI, and Git worktree workspace manager |
| registry/ | Machine-readable inventory of agents, workflows, and workspace tooling |
| tests/ | Unit/lifecycle tests for the workflow engine and workspace manager |
| work-items/ | Durable records, evidence, and approval history |
| decisions/ | Architecture Decision Records |

## Workflow CLI

The state machine uses Python's standard library; no third-party package installation is required.

Initialize a work item:

    python3 .claude/scripts/workflow.py init --workflow feature-development --id add-wishlist --title "Add product wishlist"

Supported workflow names are feature-development, bug-fix, refactoring, and architecture-change. The default is feature-development.

Inspect status and advance one validated state at a time:

    python3 .claude/scripts/workflow.py status --id add-wishlist
    python3 .claude/scripts/workflow.py advance --id add-wishlist

Record a human decision only after the user has explicitly approved or rejected the artifact:

    python3 .claude/scripts/workflow.py approve --id add-wishlist --stage requirements --decision approve --by "Human approver" --note "Requirements accepted"

Run the full Python test suite:

    python3 -m unittest discover -s .claude/tests -v

Validate the agent registry:

    python3 -m json.tool .claude/registry/registry.json

## Evidence and gate behavior

Each work item is stored under .claude/work-items/<id>/. Its workflow.json records the workflow type, current state, timestamps, transitions, and approval records.

The CLI:
- Enforces state transitions for the selected workflow.
- Rejects missing, untouched, or unresolved-template artifacts.
- Requires Result: PASS or Result: FAIL for test and review gates.
- Binds human approvals to SHA-256 hashes of all approved artifact files.
- Archives old gate evidence and resets downstream gate reports after failures.
- Archives and invalidates downstream artifacts/approvals when an upstream decision is rejected.

A failed test or review returns work to implementation. After remediation, every affected validation and review gate must run again; old PASS reports cannot be reused.

## Important boundaries

- The CLI enforces process order and records evidence; it is not a security boundary against a user or agent that can directly edit repository files.
- Keep GitHub branch protection, required status checks, and human PR review as the authoritative merge controls.
- No workflow state implies permission to push, merge, deploy, or modify cloud resources.
- Never store secrets or production data in work-item artifacts.
- Do not use this framework to bypass the repository's contribution process.
- Completion means the workflow's evidence and human approvals are complete; it does not mean the change is merged or deployed.
