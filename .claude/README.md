# Agentic Development for eShop

This directory contains the repository's Claude Code configuration and the workflow-driven SDLC framework. Keep agent definitions, skills, rules, workflows, templates, scripts, registries, and generated work-item records inside this directory.

## Quick start

From the repository root, start Claude Code and invoke:

    /feature-development <feature request>

The feature workflow creates a durable work item under .claude/work-items/<id>/, then guides the work through requirements, architecture, planning, implementation, testing, independent reviews, and human approval.

The first use should be tested on a small, low-risk feature before adopting it for production changes.

## Components

| Directory | Purpose |
|---|---|
| agents/ | Specialized Claude Code subagents |
| skills/ | Invocable workflows and reusable engineering procedures |
| rules/ | Always-on and path-scoped engineering rules |
| workflows/ | Canonical process definitions and gate criteria |
| templates/ | Standardized work-item artifacts |
| scripts/ | Deterministic workflow state and approval CLI |
| registry/ | Machine-readable inventory of agents and workflows |
| tests/ | Unit tests for the workflow CLI |
| work-items/ | Durable records, evidence, and approval history for each task |

## Workflow CLI

The state machine uses Python's standard library; no third-party package installation is required.

    python3 .claude/scripts/workflow.py init --id add-order-note --title "Add order note"
    python3 .claude/scripts/workflow.py advance --id add-order-note
    # Fill requirements.md with the requirements artifact.
    python3 .claude/scripts/workflow.py advance --id add-order-note
    # Stop at REQUIREMENTS_APPROVAL and obtain an affirmative human decision.
    python3 .claude/scripts/workflow.py approve --id add-order-note --stage requirements --decision approve --by "Human approver"
    python3 .claude/scripts/workflow.py advance --id add-order-note

Run the CLI help for all commands:

    python3 .claude/scripts/workflow.py --help

Run the workflow CLI unit tests:

    python3 -m unittest discover -s .claude/tests -v

The init command creates the work-item directory, copies artifact templates, and records the initial request. The advance command enforces sequential transitions and rejects untouched templates or unresolved {{PLACEHOLDER}} markers. Test, code-review, and security-review artifacts must begin with Result: PASS or Result: FAIL. The approve command records a named human decision and binds it to the approved artifact's SHA-256 hash. Rejected approvals invalidate downstream artifacts and approvals. Failed test or review gates archive prior gate evidence under evidence-history/ and reset gate reports, so stale PASS results cannot be reused after rework.

## Important boundaries

- The CLI enforces process order and records evidence; it is not a security boundary against a user or agent that can directly edit repository files.
- Keep GitHub branch protection, required status checks, and human PR review as the authoritative merge controls.
- No workflow state implies permission to push, merge, deploy, or modify cloud resources.
- Never store secrets or production data in work-item artifacts.
- Do not use this framework to bypass the repository's contribution process.

## Compatibility

Subagents use Claude Code's project-level .claude/agents/*.md format. Skills use .claude/skills/<skill-name>/SKILL.md. These files follow Claude Code's documented YAML frontmatter conventions; consult the current Claude Code documentation when adding newer configuration fields.
