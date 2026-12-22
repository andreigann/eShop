# Autonomous Feature Development Workflow

## Purpose

This workflow executes a bounded feature request end to end using Claude Code's native dynamic-workflow runtime and the repository's deterministic Python state machine. It uses specialized authoring agents, independent validation agents, bounded remediation loops, and an independent final evidence audit.

The existing `/feature-development` skill remains the supervised workflow with explicit human approval gates. This workflow is a separate autonomous mode; it does not weaken or rewrite the supervised process.

## Runtime architecture

- `.claude/workflows/autonomous-feature-development.js` is the Claude Code dynamic workflow entry point. It sequences and conditionally re-runs specialist subagents.
- `.claude/scripts/workflow.py` is the deterministic state/evidence ledger. It validates artifacts, advances one state at a time, branches on PASS/FAIL, archives failed evidence, and invalidates downstream reports.
- `.claude/agents/` contains role prompts and per-agent tool restrictions.
- `.claude/templates/` defines durable work-item artifacts.
- `.claude/registry/registry.json` describes the agents, engine workflows, and dynamic orchestrator.
- `.claude/work-items/<id>/` contains the request, artifacts, `workflow.json`, and `evidence-history/`.

The dynamic workflow script coordinates agents; it does not have direct file or shell access. Agents perform repository reads, writes, tests, and CLI transitions. Agent tool calls remain subject to the user's Claude Code permissions and sandboxing.

## Control pattern: centralized orchestration, not choreography

The autonomous feature workflow also uses **orchestration**, not choreography. The difference from the supervised approach is the coordinator runtime and approval policy—not the interaction pattern between agents.

```text
Claude Code Dynamic Workflow
  autonomous-feature-development.js
              | selects and invokes agents
              v
      Specialist subagents
      + requirements analyst/reviewer
      + solution architect/reviewer
      + planner/reviewer
      + implementer, QA, code reviewer, security reviewer
      + delivery auditor
              | structured results and artifacts
              v
      Dynamic Workflow coordinator
              | asks state engine to validate/advance
              v
      Python workflow.py
      state and evidence authority
              | PASS / FAIL / BLOCKED routing
              +--> next phase
              +--> bounded retry / remediation
              +--> BLOCKED for unresolved decisions
```

| Responsibility | Component |
|---|---|
| Agent orchestration | `.claude/workflows/autonomous-feature-development.js`; selects and invokes named subagents, sequences phases, interprets structured results, checks reported states, and runs bounded retries |
| Process state and evidence | `.claude/scripts/workflow.py`; validates artifacts and legal transitions, routes PASS/FAIL outcomes, archives failed evidence, and records history |
| Specialized work | Specialist subagents; inspect and modify repository files, execute tests, and produce independent review artifacts under their role/tool permissions |
| Human governance | No routine approval gates; material decisions that cannot safely be derived from the request and repository evidence return BLOCKED for human resolution |

The Python state engine is **not** the agent orchestrator. The Dynamic Workflow decides which agent to run and when; the Python engine is the deterministic state/evidence authority that accepts or rejects a transition. The coordinator also does not directly edit application files or execute shell commands; it delegates repository work to agents.

Choreography would have agents react independently to published events, with no central component deciding which agent runs next. This implementation has no peer-to-peer agent event bus and no distributed lifecycle ownership: agent results are returned to the Dynamic Workflow coordinator, which decides the next action.

Autonomous mode removes routine human approval checkpoints, but it does not remove centralized control. The coordinator still owns sequencing, gate evaluation, retry limits, and BLOCKED outcomes. This provides a single execution trace and bounded recovery path for a lifecycle whose phases have dependencies.

## Lifecycle

| State | Owner | Gate/transition |
|---|---|---|
| INTAKE | workflow-operator | Clean-tree preflight, request classification, work-item initialization |
| REQUIREMENTS_ANALYSIS | requirements-analyst | Writes `requirements.md` |
| REQUIREMENTS_VALIDATION | requirements-reviewer | PASS → architecture; FAIL → requirements rework |
| ARCHITECTURE_DESIGN | solution-architect | Writes `architecture.md` from actual repository evidence |
| ARCHITECTURE_VALIDATION | architecture-reviewer | PASS → planning; FAIL → architecture rework |
| PLANNING | planner | Writes `plan.md` |
| PLAN_VALIDATION | plan-reviewer | PASS → implementation; FAIL → planning rework |
| IMPLEMENTATION | dotnet-engineer | Implements approved plan and writes `implementation-summary.md` |
| TESTING | qa-engineer | PASS → code review; FAIL → implementation |
| CODE_REVIEW | code-reviewer | PASS → security review; FAIL → implementation |
| SECURITY_REVIEW | security-reviewer | PASS → final audit; FAIL → implementation |
| FINAL_AUDIT | workflow-operator + delivery-auditor | Final report, independent evidence audit; PASS → completed; FAIL → implementation |
| COMPLETED | orchestrator | Terminal; no commit, push, PR, merge, or deployment is performed |

All validation artifacts begin with exactly `Result: PASS` or `Result: FAIL`. A gate is not passed because an agent says it is; its report must exist and the Python engine must accept it.

## Autonomy policy

This workflow is autonomous for well-specified, bounded feature requests. The requirements, architecture, plan, test, code, security, and final-delivery checks are performed by independent agents rather than human approval records.

Autonomy is bounded:

- The bootstrap agent refuses a dirty working tree rather than stashing, resetting, or overwriting user work.
- If invoked on the default branch or an agentic/framework branch, it creates a local `feature/<work-item-id>` branch from the current commit. It continues in place only when already on a dedicated task branch (`feature/`, `bugfix/`, `refactor/`, or `architecture/`). It does not push the branch.
- A defect, behavior-preserving refactor, or material system-architecture change is routed to its dedicated workflow.
- Material product, privacy, authorization, compatibility, data-retention, or architecture decisions that cannot be derived from the request and repository evidence produce a BLOCKED result with specific questions.
- Claude Code dynamic workflows do not support interactive user input in the middle of a run. The orchestrator therefore stops safely when clarification or an explicit permission decision is required.
- The implementation/review loop is bounded to three rounds. Each requirements, architecture, and planning author/reviewer loop is bounded to three attempts.
- Agents must never fabricate evidence, treat skipped checks as passed, or make up test results.
- Tool permissions and sandboxing continue to apply. The workflow does not use blanket permission bypass.

## Human-controlled operations

Autonomous feature completion is not authorization for irreversible or externally visible repository actions. This workflow never:
- commits or pushes;
- opens or updates a pull request;
- merges branches;
- deploys or publishes;
- runs migrations against shared/production environments;
- changes repository settings or branch protection;
- stores or prints secrets/production data.

Those actions require separate explicit authorization and must follow the repository's contribution and release process.

## Failure and recovery

A failed authoring validation returns to the corresponding authoring state. A failed test or review returns to implementation. The engine archives prior gate artifacts under `evidence-history/`, resets stale downstream reports from templates, and records the transition in `workflow.json`.

A maximum retry count prevents unbounded loops. When exhausted, the dynamic workflow returns BLOCKED and leaves the work item available for inspection and manual remediation. Inspect:

```bash
python3 .claude/scripts/workflow.py status --id <work-item-id>
```

Do not manually edit `workflow.json`. A run that has returned BLOCKED is complete as an orchestration invocation; it is not automatically resumable by invoking the same slash command again. Resolve the blocker, then continue manually from the current owning phase with the appropriate specialist agent and workflow CLI, or create a new work item that explicitly references the previous one. An explicitly reused work-item ID is rejected rather than overwritten.

This differs from a dynamic workflow that is paused, stopped, or interrupted while still running. Those runs can be resumed from `/workflows` in the same Claude Code session; the runtime reuses completed agent results where possible.

## Invocation

From the repository root in a Claude Code session with dynamic workflows enabled:

```text
/autonomous-feature-development Add product wishlist functionality
```

Optional structured invocation arguments can provide `request` and `workItemId` when calling the saved workflow through an Agent SDK host.

The native workflow requires a Claude Code version that supports saved dynamic workflows and the Agent workflow runtime. If the command is not listed in `/` autocomplete, check the installed Claude Code version, workspace trust, and dynamic-workflow availability.

## Operational notes

- Monitor execution with `/workflows`.
- Dynamic workflows run in the background but do not continue on their own after the Claude Code session is exited. Resume the same session and relaunch/resume the workflow as supported by the installed version.
- Check cost and duration: each specialist invocation consumes model usage. The bounded iteration counts are safety limits, not guarantees of successful completion.
- A completed state means the engine's artifact and independent-audit gates passed. It does not mean the code was merged, deployed, or accepted by an external production environment.
