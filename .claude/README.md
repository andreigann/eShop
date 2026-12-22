# Agentic Development for eShop

This directory contains the repository's Claude Code configuration and workflow-driven SDLC framework. Keep agent definitions, skills, rules, workflow definitions, templates, scripts, registries, tests, and generated work-item records inside this directory.

## Workflow selection

| Request type | Skill | Purpose |
|---|---|---|
| New or changed user-visible behavior (supervised) | /feature-development | Requirements, architecture, plan, implementation and human approval gates |
| New feature request (autonomous) | /autonomous-feature-development | Native dynamic orchestration, independent agent validators, bounded remediation and final evidence audit |
| Existing behavior is wrong | /bug-fix | Triage, reproduction, root-cause analysis, minimal correction and regression |
| Internal structure changes without behavior change | /refactoring | Baseline, behavior-preserving design, incremental refactor and regression |
| Material service/system architecture decision | /architecture-change | Architecture assessment, ADR, migration plan and rollout validation |

Do not use a refactoring to introduce new behavior. Route behavior changes through feature development. Use architecture-change when service boundaries, contracts, data ownership, runtime topology, or system-wide decisions materially change.

## Execution architecture

The autonomous feature workflow uses centralized **orchestration**, not choreography. The Dynamic Workflow coordinator selects/invokes specialist agents and owns sequencing/retries; `.claude/scripts/workflow.py` independently validates state transitions and evidence. Agents return results to the coordinator rather than triggering each other through an event bus. Routine human approvals are replaced by reviewer agents and BLOCKED outcomes for unresolved material decisions.

## Quick start

From the repository root, start Claude Code and invoke the matching skill, for example:

    /feature-development Add product wishlist functionality
    /autonomous-feature-development Add product wishlist functionality
    /bug-fix Basket total is incorrect when a discount is applied
    /refactoring Reduce duplication in catalog query handlers without changing behavior
    /architecture-change Introduce a new service boundary for pricing

## Tutorials

- [Feature development tutorial](tutorials/feature-development.md) — end-to-end guide covering phases, artifacts, approvals, CLI usage, and rework behavior.
- [Autonomous feature development tutorial](tutorials/autonomous-feature-development.md) — end-to-end guide covering orchestration, agents, artifacts, monitoring, retries, blockers, and recovery.
- [Catalog price-filter example](tutorials/examples/catalog-price-filter.md) — guided example of the same feature through autonomous validation and bounded retry gates.
- [Catalog price-filter work item](work-items/catalog-price-range-reference/) — retrospective reference snapshot; the Dynamic Workflow and its agents were not run.

- [Autonomous feature workflow](workflows/autonomous-feature-development.md) — agent orchestration lifecycle, autonomy policy, retry behavior, and operational limits.

## Components

| Directory | Purpose |
|---|---|
| agents/ | Specialized Claude Code subagents |
| skills/ | Invocable workflows and reusable engineering procedures |
| rules/ | Engineering constraints |
| workflows/ | Canonical process definitions and native dynamic workflow scripts |
| templates/ | Standardized work-item artifacts |
| scripts/ | Deterministic workflow state and approval CLI |
| registry/ | Machine-readable inventory of agents and workflows |
| tests/ | Python state-machine tests and Node orchestration control-flow tests |
| work-items/ | Durable records, evidence, and approval history |
| decisions/ | Architecture Decision Records |

## Workflow CLI

The state machine uses Python's standard library; no third-party package installation is required.

Initialize a work item:

    python3 .claude/scripts/workflow.py init --workflow feature-development --id add-wishlist --title "Add product wishlist"

Supported workflow names are feature-development, autonomous-feature-development, bug-fix, refactoring, and architecture-change. The default is feature-development. The autonomous workflow uses independent agent gates instead of human approval records.

Inspect status and advance one validated state at a time:

    python3 .claude/scripts/workflow.py status --id add-wishlist
    python3 .claude/scripts/workflow.py advance --id add-wishlist

Record a human decision only after the user has explicitly approved or rejected the artifact:

    python3 .claude/scripts/workflow.py approve --id add-wishlist --stage requirements --decision approve --by "Human approver" --note "Requirements accepted"

Run the workflow state-machine tests:

    python3 -m unittest discover -s .claude/tests -v

Run the autonomous orchestration control-flow tests:

    node --test .claude/tests/test_orchestration.mjs

Validate the agent registry:

    python3 -m json.tool .claude/registry/registry.json

## Autonomous orchestration

Run a bounded feature request from Claude Code:

    /autonomous-feature-development Add product wishlist functionality

The saved dynamic workflow in `.claude/workflows/autonomous-feature-development.js` orchestrates the specialist agents. The Python CLI remains the durable state machine and evidence ledger. Monitor the run with `/workflows`.

The autonomous workflow:
- Performs a clean-working-tree preflight and creates a local `feature/<id>` branch when started on the default branch.
- Runs requirements, architecture, and plan authoring with separate independent validation agents.
- Implements the approved plan, runs QA, independent code and security reviews, and a final evidence audit.
- Reworks failed gates automatically, with three attempts for each analysis/validation pair and three implementation/review rounds.
- Stops with BLOCKED rather than inventing answers when scope, risk, or permissions require human input.

Dynamic workflows require a Claude Code runtime with dynamic workflow support enabled. They do not accept interactive user input mid-run; a clarification requirement ends the run safely and is returned as a blocker. A paused/stopped in-progress run can be resumed from `/workflows` in the same session. A run that has already returned BLOCKED is complete as an orchestration invocation; inspect its work item and continue manually from the owning phase rather than rerunning the slash command with the same ID.

This autonomous workflow never commits, pushes, opens a PR, merges, deploys, performs shared-environment operations, or bypasses tool permissions. Completion means the autonomous evidence gates passed, not that the change was released.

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
- Completion means the configured workflow gates are complete. Human approval gates apply to the supervised workflow; the autonomous workflow uses independent agent validators. Neither workflow implies that the change is merged or deployed.
