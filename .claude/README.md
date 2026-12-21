# Agentic Development for eShop

This directory contains the repository's Claude Code configuration and the workflow-driven SDLC framework. Keep agent definitions, skills, rules, workflows, templates, scripts, registries, and generated work-item records inside this directory.

## Quick start

From the repository root, start Claude Code and invoke:

```text
/feature-development <feature request>
```

The feature workflow creates a durable work item under `.claude/work-items/<id>/`, then guides the work through requirements, architecture, planning, implementation, testing, independent reviews, and human approval.

The first use should be tested on a small, low-risk feature before adopting it for production changes.

## Components

| Directory | Purpose |
|---|---|
| `agents/` | Specialized Claude Code subagents |
| `skills/` | Invocable workflows and reusable engineering procedures |
| `rules/` | Always-on and path-scoped engineering rules |
| `workflows/` | Canonical process definitions and gate criteria |
| `templates/` | Standardized work-item artifacts |
| `scripts/` | Deterministic workflow state and approval CLI |
| `registry/` | Machine-readable inventory of agents and workflows |
| `work-items/` | Durable records, evidence, and approval history for each task |

## Workflow CLI

The state machine is implemented with Python's standard library; no package installation is required.

```bash
python3 .claude/scripts/workflow.py init --id add-order-note --title "Add order note"
python3 .claude/scripts/workflow.py status --id add-order-note
python3 .claude/scripts/workflow.py advance --id add-order-note
python3 .claude/scripts/workflow.py approve --id add-order-note --stage requirements --decision approve --by "Approver name"
```

Run `python3 .claude/scripts/workflow.py --help` for all commands. `init` creates the work-item directory, copies the artifact templates, and records the initial request. `advance` enforces sequential transitions and validates required artifacts. `approve` records a named human decision and sends rejected work back to the corresponding authoring phase.

## Important boundaries

- The CLI enforces process order and records evidence; it is not a security boundary against a user or agent that can directly edit repository files.
- Keep GitHub branch protection, required status checks, and human PR review as the authoritative merge controls.
- No workflow state implies permission to push, merge, deploy, or modify cloud resources.
- Never store secrets or production data in work-item artifacts.
- Do not use this framework to bypass the repository's contribution process.

## Compatibility

Subagents use Claude Code's project-level `.claude/agents/*.md` format. Skills use `.claude/skills/<skill-name>/SKILL.md`. These files follow Claude Code's documented YAML frontmatter conventions; consult the current Claude Code documentation when adding newer configuration fields.
