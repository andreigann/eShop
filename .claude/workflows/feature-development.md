# Feature Development Workflow

## Objective
Deliver a feature through a controlled, auditable sequence. Work is evidence-driven; the orchestrator may delegate bounded tasks to specialized agents, but the state machine remains the authority for process order.

### Execution architecture: centralized orchestration

This workflow uses **orchestration**, not choreography. Claude Code, executing the `/feature-development` skill, is the central coordinator: it decides which phase and specialist agent runs next, gathers the result, checks it against the current work item, and advances only after the required evidence and human decision are present.

```text
Human approver
      | explicit decisions at approval gates
      v
Claude Code feature-development coordinator
      | invokes one bounded specialist at a time
      +--> Requirements Analyst
      +--> Solution Architect
      +--> Planner
      +--> .NET Engineer
      +--> QA Engineer
      +--> Code Reviewer
      +--> Security Reviewer
      |
      v
Python workflow CLI / state and evidence ledger
      | validates transitions and approval records
      +--> next permitted phase or return to rework
```

| Responsibility | Component |
|---|---|
| Workflow coordination | Claude Code running `/feature-development`; the skill/procedure acts as coordinator, not a separate distributed service |
| Process state and evidence | `.claude/scripts/workflow.py`; validates allowed transitions, artifacts, and approval records |
| Specialized work | Specialist subagents; perform bounded analysis, implementation, testing, or review tasks |
| Human governance | The human approver explicitly accepts or rejects requirements, architecture, plan, and final delivery |

The Python CLI is **not** the agent orchestrator. It is the deterministic state authority and evidence ledger. The coordinator decides what to invoke; the CLI decides whether the proposed state transition is valid. Agent outputs return to the coordinator rather than triggering other agents directly.

Choreography would mean agents independently subscribe to or emit events (for example, `RequirementsApproved`) and start their own work without a central coordinator selecting the next participant. This workflow does not implement that event-driven model: there is no peer-to-peer agent event bus or distributed ownership of lifecycle transitions.

Centralized orchestration is intentional because human approval gates, ordered phases, and explicit rework paths need a single, inspectable control point. GitHub Actions and other external automation are not participants in the agent-to-agent control loop.

## Workspace policy

Each work item has one primary workflow workspace. Requirements, architecture, plan, approval records, workflow state, implementation summary, test results, reviews, and final report are authoritative only in that primary workspace.

Implementation is serial in the primary workspace by default. After plan approval, the coordinator may use parallel-dotnet-engineer for independent code tasks with disjoint file ownership and no dependency on uncommitted outputs. The worker runs in a Claude Code native isolated worktree based on the primary workspace HEAD. The coordinator must pass approved artifact excerpts explicitly because work-item files in the primary workspace are not automatically present in an isolated worktree.

Register each worker, inspect its exact diff and tests, export its changes, and integrate accepted patches into the primary workspace using .claude/scripts/workspace.py. Resolve stale-base and conflict errors explicitly; never force integration. The primary HEAD must remain stable while a parallel batch is being registered and its patches integrated. If a later task depends on an earlier uncommitted integration, use serial implementation or establish a new clean baseline.

QA, code review, and security review run only after integration and must inspect the same combined primary diff. No isolated worker may write canonical workflow artifacts or advance workflow state. Full operating instructions live in .claude/rules/workspaces.md and the /workspace-management skill.

## Lifecycle

| State | Owner | Required evidence to leave the state | Next state |
|---|---|---|---|
| INTAKE | Human + orchestrator | Initial request captured | REQUIREMENTS_ANALYSIS |
| REQUIREMENTS_ANALYSIS | Requirements Analyst | `requirements.md` is complete and testable | REQUIREMENTS_APPROVAL |
| REQUIREMENTS_APPROVAL | Human | Explicit approval recorded in `workflow.json` | ARCHITECTURE_DESIGN |
| ARCHITECTURE_DESIGN | Solution Architect | `architecture.md` describes impact, alternatives, risks, and decisions | ARCHITECTURE_APPROVAL |
| ARCHITECTURE_APPROVAL | Human | Explicit approval recorded | PLANNING |
| PLANNING | Planner | `plan.md` contains sequenced tasks and acceptance checks | PLAN_APPROVAL |
| PLAN_APPROVAL | Human | Explicit approval recorded | IMPLEMENTATION |
| IMPLEMENTATION | .NET Engineer | `implementation-summary.md` identifies code changes and outstanding work | TESTING |
| TESTING | QA Engineer | `test-results.md` has `Result: PASS` or `Result: FAIL` with command output/evidence | CODE_REVIEW or IMPLEMENTATION |
| CODE_REVIEW | Independent Code Reviewer | `code-review.md` has `Result: PASS` or `Result: FAIL` and findings | SECURITY_REVIEW or IMPLEMENTATION |
| SECURITY_REVIEW | Independent Security Reviewer | `security-review.md` has `Result: PASS` or `Result: FAIL` and findings | FINAL_APPROVAL or IMPLEMENTATION |
| FINAL_APPROVAL | Human | Final report exists and explicit release approval is recorded | COMPLETED |
| COMPLETED | Orchestrator | Final summary and evidence links | Terminal |

A failed test, code review, or security review returns the work item to IMPLEMENTATION. After remediation, rerun testing and both reviews; do not reuse stale PASS artifacts.

A rejected requirements, architecture, or plan approval returns the work item to the corresponding authoring state. A rejected final approval returns it to implementation.

## Human approval gates
Human approval is required after:
1. Requirements analysis: scope, user outcomes, and acceptance criteria.
2. Architecture design: proposed solution, interfaces, data changes, and material trade-offs.
3. Planning: implementation sequence, test strategy, and risk.
4. Final review: implementation evidence, test results, code review, security review, and residual risks.

The orchestrator must stop at each gate and ask the user. It may record approval only after an explicit affirmative response. Silence, generated content, an agent's recommendation, or passing tests are not approval.

## Artifact contract

Each work item is stored in `.claude/work-items/<id>/`:
- `request.md`
- `requirements.md`
- `architecture.md`
- `plan.md`
- `implementation-summary.md`
- `test-results.md`
- `code-review.md`
- `security-review.md`
- `final-report.md`
- `workflow.json` — state, timestamps, transition history, and approval records

The templates in `.claude/templates/` define the minimum contents. Replace placeholders with evidence; do not leave `TBD` or `NOT_RUN` in a gate artifact.

## Orchestrator responsibilities
- Inspect the repository and current Git status before changing application files.
- Identify the actual services, projects, tests, and conventions affected by the request.
- Delegate analysis and reviews to the appropriate subagents; give each a bounded objective and relevant context.
- Persist each artifact before advancing the state.
- Keep each approval decision and rejection reason in the workflow history.
- Run only repository-supported commands and record their exact results.
- Ensure code review and security review are independent of implementation.
- Report skipped checks and unresolved risks honestly.

## Out of scope
This workflow does not authorize commits, pushes, PR creation, merging, deployment, database migrations against shared environments, or destructive operations. Obtain separate explicit authorization for those actions.
