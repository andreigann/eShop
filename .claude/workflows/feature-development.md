# Feature Development Workflow

## Objective
Deliver a feature through a controlled, auditable sequence. Work is evidence-driven; the orchestrator may delegate bounded tasks to specialized agents, but the state machine remains the authority for process order.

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
