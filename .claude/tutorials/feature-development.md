# Tutorial: Delivering a Feature with the Agentic Workflow

This tutorial is the practical, end-to-end reference for implementing a new feature in this repository with Claude Code. It explains how to start a work item, what each phase must produce, where human decisions are required, how to operate the workflow CLI, and how to recover from failed reviews.

> **Source of truth:** The executable state rules live in \`.claude/scripts/workflow.py\`; the canonical lifecycle and governance are in \`.claude/workflows/feature-development.md\`; the Claude Code procedure is in \`.claude/skills/feature-development/SKILL.md\`. This tutorial explains how to use them. When details differ, follow those canonical files and the CLI.

## 1. What this workflow does

The feature-development workflow takes a request through requirements, architecture, planning, implementation, testing, independent reviews, and final human approval. It creates a durable work-item directory containing the request, design decisions, implementation summary, validation evidence, reviews, and approval history.

The main responsibilities are separated:

- **Claude Code (orchestrator):** coordinates the phases, delegates bounded work to specialist agents, checks consistency, maintains artifacts, and advances the state machine.
- **Specialist agents:** analyze requirements, inspect architecture, plan, implement, test, and independently review the change.
- **Human approver:** makes the explicit decisions at the approval gates. Agent recommendations and passing tests are not substitutes for approval.
- **Workflow CLI:** enforces permitted state transitions, checks required artifacts and approval records, and records the work-item history.
- **GitHub Actions:** validates the workflow infrastructure. It does not prove that a particular feature is correct.

The state machine is a process-control and evidence-recording tool, not a security boundary or an autonomous release system. Completion does **not** commit, push, create a pull request, merge, or deploy the feature.

### Orchestration vs. choreography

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

## 2. Lifecycle at a glance

\`\`\`text
INTAKE
  |
  v
REQUIREMENTS_ANALYSIS
  |
  v
REQUIREMENTS_APPROVAL  <--- Human approval #1
  |
  v
ARCHITECTURE_DESIGN
  |
  v
ARCHITECTURE_APPROVAL  <--- Human approval #2
  |
  v
PLANNING
  |
  v
PLAN_APPROVAL          <--- Human approval #3
  |
  v
IMPLEMENTATION
  |
  v
TESTING -------------- FAIL
  |                       |
 PASS                    v
  |                 IMPLEMENTATION
  v                       |
CODE_REVIEW -------------+
  |                       |
 PASS                    FAIL
  |                       |
  v                       v
SECURITY_REVIEW ------> IMPLEMENTATION
  |
 PASS
  v
FINAL_APPROVAL         <--- Human approval #4
  |
  v
COMPLETED
\`\`\`

A failed test, code review, or security review returns the work item to \`IMPLEMENTATION\`. After the correction, testing and both reviews must be repeated. Do not reuse stale PASS reports.

A rejected requirements, architecture, or plan approval returns the work item to the relevant authoring phase. A rejected final approval returns it to implementation.

## 3. Prerequisites and repository preparation

1. Open a terminal at the repository root.
2. Ensure Claude Code is available and the repository's Claude configuration is loaded.
3. Ensure Python 3 is available. The workflow CLI uses only the Python standard library; no third-party Python packages are needed.
4. Review the current Git state before doing anything:

   \`\`\`bash
   git status --short --branch
   git branch --show-current
   \`\`\`

5. Do not overwrite or discard existing user changes. Start from the intended feature branch, following the repository's contribution policy. Do not assume the workflow creates a branch for you.
6. Read the repository and Claude instructions when starting a new session:

   - \`README.md\`
   - \`.claude/CLAUDE.md\`
   - \`.claude/README.md\`
   - \`.claude/workflows/feature-development.md\`

This repository is a .NET 11 e-commerce application with a services-based architecture and .NET Aspire. Inspect the actual projects, service boundaries, API contracts, persistence, UI/client code, tests, and existing conventions relevant to the request. Do not assume a different repository's architecture or technology choices.

## 4. Start a feature request

Start Claude Code from the repository root:

\`\`\`bash
claude
\`\`\`

Invoke the skill explicitly with the feature request:

\`\`\`text
/feature-development Add product wishlist functionality
\`\`\`

Use a clear outcome-oriented description. For example:

\`\`\`text
/feature-development Allow authenticated customers to add and remove products from a personal wishlist and view the wishlist from their account
\`\`\`

The skill treats the invocation text as the initial request. If the intended outcome is materially ambiguous, the orchestrator should ask one focused question before starting.

### Work-item ID

The orchestrator chooses a unique, short, kebab-case ID derived from the feature name. Example: \`product-wishlist\`.

IDs must contain 1–60 lowercase letters, digits, or hyphens, and must start and end with a letter or digit. Existing work-item directories must not be reused.

### Initialize the work item

The orchestrator initializes the work item through the CLI:

\`\`\`bash
python3 .claude/scripts/workflow.py init \
  --id product-wishlist \
  --title "Add product wishlist functionality" \
  --description "Allow authenticated customers to save products to a personal wishlist."
\`\`\`

The default workflow is \`feature-development\`. It can also be selected explicitly:

\`\`\`bash
python3 .claude/scripts/workflow.py init \
  --workflow feature-development \
  --id product-wishlist \
  --title "Add product wishlist functionality"
\`\`\`

Initialization creates \`.claude/work-items/product-wishlist/\`, copies the relevant templates, creates \`request.md\`, and writes \`workflow.json\` with the initial state \`INTAKE\`.

Inspect the state:

\`\`\`bash
python3 .claude/scripts/workflow.py status --id product-wishlist
\`\`\`

Advance from intake to requirements analysis:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

The orchestrator should do this only after confirming the initial request has been captured correctly.

## Workspace model: primary workflow and isolated implementation

Use one primary workspace per work item. It owns the requirements, architecture, plan, approvals, workflow state, implementation summary, test results, reviews, and final report. Start Claude Code with claude --worktree <work-item-id> when the entire work item should be isolated from the developer's current checkout; otherwise use the current linked feature worktree.

After the workflow item is initialized, register the current worktree:

    python3 .claude/scripts/workspace.py init --id <work-item-id> --path "$PWD"

Implementation stays serial in the primary workspace unless the approved plan contains tasks that are truly independent, have disjoint file ownership, and do not depend on uncommitted outputs. For such tasks, use parallel-dotnet-engineer, which Claude Code runs in its own native worktree. The project configuration sets worktree.baseRef to head, so the worker starts from the current local primary HEAD rather than the remote default branch.

All workers in a parallel batch must be created/registered before any patch is integrated. Pass approved requirements, architecture, and task-specific plan excerpts explicitly; do not assume generated work-item files exist in isolated worktrees. For each returned worker:
1. Register the exact worktree path with workspace.py register.
2. Review the worker diff and focused test evidence, then capture its hand-off with workspace.py ready.
3. Export a patch with workspace.py export and inspect the patch stored under workspace-patches/.
4. Integrate an accepted patch with workspace.py integrate. This verifies the patch hash, checks the primary base commit, runs git apply --check, and applies without committing.
5. After all patches are integrated, inspect the combined diff and run QA, code review, and security review in the primary workspace.

If the tasks overlap, depend on other workers' uncommitted output, or require uncommitted changes in the primary workspace, use serial implementation. Resolve conflicts and stale-base errors explicitly; never force integration. Full commands and rejection/discard procedures are documented in .claude/rules/workspaces.md and the /workspace-management skill.

## 5. Execute the workflow phase by phase

For every phase, the orchestrator should use the relevant specialist agent, inspect its output, and persist the result in the work-item directory. Delegated agents should receive a bounded objective and relevant repository context. The orchestrator remains accountable for completeness and consistency.

### Phase 1 — Requirements analysis

**State:** \`REQUIREMENTS_ANALYSIS\`  
**Owner:** Requirements Analyst  
**Artifact:** \`requirements.md\`

The analyst turns the request into testable requirements. The specification should include:

- Problem statement and intended user outcome.
- In-scope and explicitly out-of-scope behavior.
- Actors and user journeys.
- Functional and non-functional requirements.
- Testable acceptance criteria.
- Edge cases and expected error behavior.
- Dependencies, assumptions, open questions, and risks.

Acceptance criteria should be observable and verifiable. Avoid vague statements such as "the feature should be fast" without a measurable target or agreed verification method.

Before leaving this state, inspect \`requirements.md\` and ensure it is complete. Then advance:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

This moves the work item to \`REQUIREMENTS_APPROVAL\`.

### Approval gate 1 — Requirements

The orchestrator presents the complete requirements and asks for an explicit decision. Review scope, user outcomes, acceptance criteria, assumptions, and unresolved questions.

Do not proceed on silence, implied consent, a generated recommendation, or a previous general authorization.

After an explicit approval, record the decision:

\`\`\`bash
python3 .claude/scripts/workflow.py approve \
  --id product-wishlist \
  --stage requirements \
  --decision approve \
  --by "Approver identifier" \
  --note "Requirements and acceptance criteria approved."
\`\`\`

Then advance:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

The state becomes \`ARCHITECTURE_DESIGN\`.

If changes are requested, record a rejection with a useful reason using \`--decision reject\`. The CLI returns the item to \`REQUIREMENTS_ANALYSIS\`, archives/invalidate downstream work as configured, and requires the revised requirements to go through approval again.

### Phase 2 — Architecture design

**State:** \`ARCHITECTURE_DESIGN\`  
**Owner:** Solution Architect  
**Artifact:** \`architecture.md\`

The architect must inspect the real eShop implementation before proposing changes. Trace the relevant service(s), project references, Aspire topology, persistence mechanisms, API/event contracts, UI/client integration, and existing patterns. Cite actual repository paths and symbols in the artifact where practical.

The proposal should document:

- Current-state findings and affected components.
- Proposed design and end-to-end data/control flow.
- API, event, and persistence contracts, including compatibility implications.
- Security and privacy considerations.
- Failure modes, reliability, logging, metrics, and observability.
- Alternatives considered and why they were not selected.
- Rollout and rollback considerations.
- Key decisions and whether an ADR is recommended.
- Assumptions and questions requiring resolution.

Do not silently expand the feature into a service-boundary or system-wide architecture change. If the request entails a material architectural decision, stop and determine whether the dedicated \`/architecture-change\` workflow is more appropriate.

After reviewing the artifact, advance to the approval state:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

### Approval gate 2 — Architecture

Review the proposed solution, affected services, data contracts, security, alternatives, operational consequences, and rollout/rollback approach.

Record explicit approval:

\`\`\`bash
python3 .claude/scripts/workflow.py approve \
  --id product-wishlist \
  --stage architecture \
  --decision approve \
  --by "Approver identifier" \
  --note "Architecture proposal approved."
\`\`\`

Then advance to planning:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

If rejected, record \`--decision reject\` and the reason. The workflow returns to \`ARCHITECTURE_DESIGN\`; downstream artifacts and approvals are invalidated according to the state-machine definition.

### Phase 3 — Implementation planning

**State:** \`PLANNING\`  
**Owner:** Planner  
**Artifact:** \`plan.md\`

The planner converts the approved design into a sequence of small, reviewable implementation tasks. The plan should identify:

- Ordered tasks and target projects/files/components.
- Dependencies and task completion criteria.
- Tests to add or update for each behavior.
- Validation commands and expected outcomes.
- Risks and mitigations.
- Rollout and rollback considerations.
- Stop conditions that require a return to an approval gate.

Tasks should be specific enough for an engineer to execute without inventing scope or architecture. Include migration/configuration work only when supported by the approved design and repository evidence.

Advance after the plan is complete:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

### Approval gate 3 — Implementation plan

Review sequencing, affected areas, dependencies, test coverage, risks, and stop conditions. This is the final planned-scope checkpoint before implementation.

Record approval:

\`\`\`bash
python3 .claude/scripts/workflow.py approve \
  --id product-wishlist \
  --stage plan \
  --decision approve \
  --by "Approver identifier" \
  --note "Implementation plan approved."
\`\`\`

Then advance:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

The state becomes \`IMPLEMENTATION\`.

### Phase 4 — Implementation

**State:** \`IMPLEMENTATION\`  
**Owner:** .NET Engineer  
**Artifact:** \`implementation-summary.md\`

The engineer implements the approved plan, using existing repository conventions and keeping changes scoped. The orchestrator may delegate bounded coding tasks, but must integrate the results and check that they remain coherent with the approved requirements and architecture.

Engineering expectations:

- Inspect the target code and tests before editing.
- Prefer existing abstractions and libraries; justify any new dependency.
- Keep behavior changes covered by automated tests.
- Preserve the services-based architecture and Aspire model unless an approved decision says otherwise.
- Treat warnings as errors, consistent with repository build settings.
- Do not introduce unrelated refactoring or opportunistic upgrades.
- Stop and seek renewed approval if implementation reveals a material scope, contract, data, or architecture change.

The implementation summary should record changed files/components, delivered behavior, tests added or updated, migrations/configuration changes, and known limitations or unfinished work.

Advance only when implementation is ready for validation:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

The state becomes \`TESTING\`.

### Phase 5 — Testing and QA

**State:** \`TESTING\`  
**Owner:** QA Engineer  
**Artifact:** \`test-results.md\`

QA should validate the approved acceptance criteria against the implementation. Start with focused tests for the changed code, then run broader relevant checks.

Repository-documented commands include:

\`\`\`bash
dotnet test --solution eShop.Web.slnf
\`\`\`

For browser journeys, the repository documents:

\`\`\`bash
npm ci
npx playwright install chromium
npm run test:e2e
\`\`\`

Playwright journeys start the Aspire AppHost and require a working container runtime. Run only the checks relevant to the feature and the available environment. Do not install dependencies, launch infrastructure, access external services, or run expensive tests without considering the environment and applicable permissions.

The QA artifact must contain:

- The exact command(s) executed.
- Exit codes, test counts, and meaningful output summaries.
- The acceptance criteria covered by each test and the evidence.
- Failures and their reproduction details, if any.
- Skipped checks and the reason each was skipped.
- An evidence-based overall assessment.

Its first line must be exactly one of:

\`\`\`text
Result: PASS
\`\`\`

or

\`\`\`text
Result: FAIL
\`\`\`

Advance after writing the completed report:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

A PASS moves to \`CODE_REVIEW\`. A FAIL causes the CLI to archive the previous gate evidence, reset the affected downstream reports, and return the work item to \`IMPLEMENTATION\`. Fix the implementation, then rerun testing and the subsequent reviews.

### Phase 6 — Independent code review

**State:** \`CODE_REVIEW\`  
**Owner:** Code Reviewer  
**Artifact:** \`code-review.md\`

The reviewer examines the actual Git diff against the approved requirements and plan. This role is independent: the reviewer must not implement fixes or simply rely on the implementation summary.

Review at least:

- Correctness and acceptance-criteria coverage.
- Regressions and edge cases.
- Error handling and data consistency.
- Maintainability and consistency with repository patterns.
- Test quality and missing test cases.
- Scope drift from approved requirements and plan.

Record findings with severity and file/line references where possible, explain their impact, and state whether each finding was resolved or remains open. The first line must be exactly \`Result: PASS\` or \`Result: FAIL\`.

Advance after the report is complete:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

PASS moves to \`SECURITY_REVIEW\`. FAIL returns to \`IMPLEMENTATION\`; fix the findings and rerun all required gates.

### Phase 7 — Independent security review

**State:** \`SECURITY_REVIEW\`  
**Owner:** Security Reviewer  
**Artifact:** \`security-review.md\`

The security reviewer independently assesses the changed components and their trust boundaries. Consider the risks relevant to the feature, including:

- Authentication and authorization, including object-level access.
- Input validation and abuse cases.
- Sensitive data exposure and privacy.
- Secrets and configuration handling.
- Dependency and deployment/configuration risks.
- Logging and telemetry that could expose sensitive values.
- API and service-to-service trust boundaries.

Record what was actually checked, findings with evidence and severity, residual risks, and checks not performed. Do not claim a control was verified unless it was examined. The first line must be exactly \`Result: PASS\` or \`Result: FAIL\`.

Advance after the report is complete:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

PASS moves to \`FINAL_APPROVAL\`. FAIL returns to \`IMPLEMENTATION\`; after remediation, rerun testing, code review, and security review. Do not preserve an earlier PASS report as evidence for a changed implementation.

### Phase 8 — Final report and release approval

**State:** \`FINAL_APPROVAL\`  
**Owner:** Orchestrator prepares evidence; human makes the decision  
**Artifact:** \`final-report.md\`

The final report consolidates:

- Delivered outcome compared with the approved requirements.
- Changed services, projects, and files.
- Tests and validation commands with results.
- Code-review and security-review outcomes.
- Approval decisions.
- Residual risks, limitations, and skipped checks.
- Current release status (for example, not merged or not deployed).

Advance to the final approval state only after the report is complete:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

Present the final report and supporting evidence. Ask the human approver for an explicit release decision.

Record approval:

\`\`\`bash
python3 .claude/scripts/workflow.py approve \
  --id product-wishlist \
  --stage release \
  --decision approve \
  --by "Approver identifier" \
  --note "Final evidence reviewed; release approval granted."
\`\`\`

Then advance to completion:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

The state becomes \`COMPLETED\`.

A rejected final approval returns the work item to implementation and invalidates affected downstream evidence. Address the requested changes, repeat the relevant validation/review cycle, prepare an updated final report, and request approval again.

## 6. Work-item files

All durable records for the example work item live under:

\`\`\`text
.claude/work-items/product-wishlist/
├── request.md
├── workflow.json
├── requirements.md
├── architecture.md
├── plan.md
├── implementation-summary.md
├── test-results.md
├── code-review.md
├── security-review.md
└── final-report.md
\`\`\`

The exact contents are governed by templates in \`.claude/templates/\`. \`workflow.json\` records the workflow type, current state, timestamps, transition history, and approval records. Do not edit this file manually.

If a failed gate or rejected approval causes evidence to be reset, the previous evidence is preserved under an \`evidence-history/\` subdirectory in the work item.

## 7. Operating the workflow CLI

Run commands from the repository root. Replace \`product-wishlist\` with the actual work-item ID.

### Check the current state

\`\`\`bash
python3 .claude/scripts/workflow.py status --id product-wishlist
\`\`\`

The status output includes the current state, recorded approvals, history count, and artifact directory.

### Advance one state

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist
\`\`\`

Advance exactly one state at a time, after the artifact for the current phase has been written and checked. The CLI rejects missing or invalid required artifacts and prevents advancement past an approval gate without an approval record.

An optional note can be attached to a transition:

\`\`\`bash
python3 .claude/scripts/workflow.py advance --id product-wishlist --note "Focused implementation and tests are complete."
\`\`\`

### Record an approval or rejection

Supported feature-development approval stage names are:

| Gate | CLI stage |
|---|---|
| Requirements | \`requirements\` |
| Architecture | \`architecture\` |
| Plan | \`plan\` |
| Final release | \`release\` |

Approval example:

\`\`\`bash
python3 .claude/scripts/workflow.py approve \
  --id product-wishlist \
  --stage requirements \
  --decision approve \
  --by "Approver identifier" \
  --note "Requirements accepted."
\`\`\`

Rejection example:

\`\`\`bash
python3 .claude/scripts/workflow.py approve \
  --id product-wishlist \
  --stage requirements \
  --decision reject \
  --by "Approver identifier" \
  --note "Clarify wishlist sharing permissions and update acceptance criteria."
\`\`\`

The CLI records a SHA-256 hash for each artifact covered by an approval. If an approved artifact changes afterwards, the next advance is blocked and approval must be obtained again.

## 8. Validation and evidence rules

The workflow CLI checks that required artifacts exist, are non-empty, differ from untouched templates, and do not contain recognized unresolved placeholders such as \`TBD\`, \`TODO: fill\`, \`[replace\`, \`NOT_RUN\`, or template braces. Test and review reports must start with exactly \`Result: PASS\` or \`Result: FAIL\`.

These checks are deliberately limited. The CLI does **not** prove that:

- A test command was actually executed.
- The recorded output is genuine or complete.
- The acceptance criteria are correctly implemented.
- The review was sufficiently thorough or independent.
- A PASS conclusion is technically justified.

The responsible agent and orchestrator must inspect the actual source, diff, test output, and review evidence before accepting a gate. Never invent results or use PASS to bypass a missing test or review. Report unavailable checks as skipped, with the reason.

The CLI is not tamper-proof: someone with direct filesystem access could manually edit artifacts or \`workflow.json\`. Git history, branch protection, required status checks, and human pull-request review remain important repository controls.

## 9. Failure and rework behavior

| Situation | Expected workflow behavior | What to do |
|---|---|---|
| Requirements rejected | Returns to \`REQUIREMENTS_ANALYSIS\`; downstream artifacts/approvals are invalidated as configured | Revise requirements and request approval again |
| Architecture rejected | Returns to \`ARCHITECTURE_DESIGN\`; downstream artifacts/approvals are invalidated as configured | Revise the design and request approval again |
| Plan rejected | Returns to \`PLANNING\`; downstream artifacts/approvals are invalidated as configured | Revise the plan and request approval again |
| Testing reports FAIL | Archives gate reports, resets affected reports, returns to \`IMPLEMENTATION\` | Fix code, rerun tests, then repeat both reviews |
| Code review reports FAIL | Returns to \`IMPLEMENTATION\` and invalidates stale gate evidence | Address findings, rerun tests and both reviews |
| Security review reports FAIL | Returns to \`IMPLEMENTATION\` and invalidates stale gate evidence | Address findings, rerun tests and both reviews |
| Final approval rejected | Returns to \`IMPLEMENTATION\`; affected evidence is invalidated | Resolve requested changes and repeat validation/review as needed |

The state machine's archive/reset behavior preserves previous gate evidence for traceability. Treat archived evidence as historical; it does not demonstrate that the current implementation passed.

## 10. Completion checklist

Before considering the work item complete, verify:

- [ ] The work item was initialized with the correct request and unique ID.
- [ ] Requirements are testable and were explicitly approved.
- [ ] Architecture was based on inspected repository code and was explicitly approved.
- [ ] The implementation plan was reviewed and explicitly approved.
- [ ] Implementation matches the approved scope and has an implementation summary.
- [ ] Relevant tests were run and their exact outcomes recorded.
- [ ] Code review was independent and has a recorded result.
- [ ] Security review was independent and has a recorded result.
- [ ] Failures were fixed and all affected gates were rerun.
- [ ] Final report accurately describes evidence, limitations, and residual risks.
- [ ] Final human approval was explicitly recorded.
- [ ] CLI status reports \`COMPLETED\`.

After completion, use the normal repository contribution process for commits, pushes, pull requests, merge, and deployment. These actions are outside this workflow and require their own authorization.

## 11. Quick reference

For a feature named "Add product wishlist":

\`\`\`bash
# Initialize
python3 .claude/scripts/workflow.py init \
  --id product-wishlist \
  --title "Add product wishlist functionality"

# Inspect
python3 .claude/scripts/workflow.py status --id product-wishlist

# Advance one state after each phase artifact is complete
python3 .claude/scripts/workflow.py advance --id product-wishlist

# Record each human decision at the matching approval state
python3 .claude/scripts/workflow.py approve \
  --id product-wishlist \
  --stage requirements \
  --decision approve \
  --by "Approver identifier" \
  --note "Requirements accepted."

# Verify final state
python3 .claude/scripts/workflow.py status --id product-wishlist
\`\`\`

For normal use, invoke \`/feature-development <feature request>\` in Claude Code and let the skill coordinate the phases. Use the CLI directly to inspect and understand the workflow state, or when operating the process manually.
