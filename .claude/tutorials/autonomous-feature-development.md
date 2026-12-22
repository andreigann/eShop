# Tutorial: Running the Autonomous Feature Development Workflow

This tutorial explains how to execute and operate the autonomous feature-development workflow in this repository. It is intended as a practical reference for developers using Claude Code, including how to start a run, understand the agents and artifacts, monitor progress, interpret failures, and recover safely.

> **Source of truth:** The native orchestrator is \`.claude/workflows/autonomous-feature-development.js\`. The process definition is \`.claude/workflows/autonomous-feature-development.md\`, the deterministic state machine is \`.claude/scripts/workflow.py\`, and the agent roles are defined under \`.claude/agents/\`. This tutorial describes how those components work together.

## 1. What "autonomous" means here

The autonomous workflow coordinates specialist agents from the initial feature request through implementation and independent delivery review. It does not require the normal human approval checkpoints used by \`/feature-development\`.

Instead, it uses independent validation agents at the requirements, architecture, plan, test, code-review, security-review, and final-audit stages. Failed validations are routed back to the phase that owns the correction, subject to bounded retry limits.

Autonomous does **not** mean unrestricted:

- The workflow only accepts bounded feature requests with sufficiently clear product intent.
- It stops when a material product, privacy, authorization, compatibility, data-retention, or architecture decision requires human input.
- It obeys Claude Code permissions and sandboxing; it does not bypass permission prompts.
- It does not commit, push, create a PR, merge, deploy, publish, or run migrations against shared/production environments.
- It records evidence, but does not make the evidence tamper-proof. Independent reviewers must inspect the real repository and test output.

Choose the workflow that matches the work:

| Request | Command |
|---|---|
| New feature, with explicit human approval checkpoints | \`/feature-development\` |
| New bounded feature, with independent agent validators | \`/autonomous-feature-development\` |
| Existing behavior is incorrect | \`/bug-fix\` |
| Internal restructuring without behavior change | \`/refactoring\` |
| Material service-boundary, contract, data-ownership, or runtime-topology change | \`/architecture-change\` |

Do not choose autonomous feature development merely to avoid a decision that needs a product owner, security owner, or architect.

## 2. Runtime architecture

The orchestration is split into three cooperating layers.

| Layer | Implementation | Responsibility |
|---|---|---|
| Coordinator | \`.claude/workflows/autonomous-feature-development.js\` | Calls agents, sequences phases, interprets structured results, performs bounded retries, and checks reported states |
| State and evidence engine | \`.claude/scripts/workflow.py\` | Enforces permitted transitions, validates artifacts and PASS/FAIL markers, archives failed evidence, and records history |
| Specialist roles | \`.claude/agents/*.md\` | Inspect source, write phase artifacts, implement code, run tests, and independently review results |

The coordinator does not directly edit application files or execute shell commands. It invokes named subagents. The agents have role-specific tool permissions and perform the repository work. The workflow engine is the durable process ledger; the coordinator's response alone is not authoritative.

The agent and workflow registry is in \`.claude/registry/registry.json\`.

### Orchestration vs. choreography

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

## 3. Prerequisites

Before invoking the workflow:

1. Check out the orchestration branch that contains this implementation.
2. Open the repository root in a Claude Code session.
3. Use a Claude Code version and configuration that support saved Dynamic Workflows and the Agent workflow runtime.
4. Ensure the repository is trusted and the required tools (Git, Python 3, Node/.NET as applicable) are available.
5. Ensure the working tree is clean before starting a new feature run.

Example checkout commands:

\`\`\`bash
git fetch origin
git switch --track origin/agentic/autonomous-orchestration-engine
\`\`\`

If the local tracking branch already exists, use:

\`\`\`bash
git switch agentic/autonomous-orchestration-engine
git pull --ff-only
\`\`\`

Inspect the repository state:

\`\`\`bash
git status --short --branch
git branch --show-current
\`\`\`

The bootstrap agent intentionally stops if there are uncommitted changes. Commit, discard, or otherwise resolve your local changes yourself before starting; the workflow will not stash, reset, clean, or overwrite them.

If the slash command does not appear in Claude Code's command autocomplete, verify the installed version, workspace trust, and Dynamic Workflow support. The Python state machine and unit tests can run without Dynamic Workflows, but the end-to-end agent coordinator cannot.

## 4. Start an autonomous feature

Start Claude Code from the repository root:

\`\`\`bash
claude
\`\`\`

Invoke the workflow with a clear, outcome-oriented feature request:

\`\`\`text
/autonomous-feature-development Add product wishlist functionality
\`\`\`

A more specific request gives the agents better constraints. For example:

\`\`\`text
/autonomous-feature-development Allow authenticated customers to add and remove products from a personal wishlist, view saved products from their account, and move a wishlist product into the basket.
\`\`\`

Describe the desired user outcome and any known business constraints. Avoid prescribing implementation details unless they are actual requirements. The architect and planner must inspect the codebase before proposing a design.

### Work-item ID

The coordinator derives a short kebab-case work-item ID from the request unless a structured workflow host supplied one. The bootstrap operator checks for an existing work item and chooses a unique suffix if necessary.

Work-item IDs are constrained by the state machine to 1–60 lowercase letters, digits, or hyphens, beginning and ending with a letter or digit.

### Bootstrap behavior

The workflow operator:

1. Classifies the request as a bounded feature.
2. Stops if the request belongs to a different workflow or requires a material unanswered decision.
3. Checks Git status and the current branch.
4. Creates a local \`feature/<work-item-id>\` branch when launched from the default branch, an \`agentic/*\` framework branch, or another non-task branch.
5. Continues in place only when already on a dedicated task branch using a recognized prefix (\`feature/\`, \`bugfix/\`, \`refactor/\`, or \`architecture/\`).
6. Initializes the work item with the \`autonomous-feature-development\` workflow type.
7. Advances from \`INTAKE\` to \`REQUIREMENTS_ANALYSIS\` and verifies the state.

The new feature branch is local. It is not pushed. Do not start a feature run while standing on a branch containing unrelated uncommitted work.

## 5. End-to-end lifecycle

The coordinator executes the stages below in order. It may rerun a stage when the independent validator reports actionable failures.

| State | Agent | Main artifact | Success transition |
|---|---|---|---|
| \`INTAKE\` | workflow-operator | \`request.md\`, \`workflow.json\` | \`REQUIREMENTS_ANALYSIS\` |
| \`REQUIREMENTS_ANALYSIS\` | requirements-analyst | \`requirements.md\` | \`REQUIREMENTS_VALIDATION\` |
| \`REQUIREMENTS_VALIDATION\` | requirements-reviewer | \`requirements-review.md\` | \`ARCHITECTURE_DESIGN\` |
| \`ARCHITECTURE_DESIGN\` | solution-architect | \`architecture.md\` | \`ARCHITECTURE_VALIDATION\` |
| \`ARCHITECTURE_VALIDATION\` | architecture-reviewer | \`architecture-review.md\` | \`PLANNING\` |
| \`PLANNING\` | planner | \`plan.md\` | \`PLAN_VALIDATION\` |
| \`PLAN_VALIDATION\` | plan-reviewer | \`plan-review.md\` | \`IMPLEMENTATION\` |
| \`IMPLEMENTATION\` | dotnet-engineer | \`implementation-summary.md\` | \`TESTING\` |
| \`TESTING\` | qa-engineer | \`test-results.md\` | \`CODE_REVIEW\` |
| \`CODE_REVIEW\` | code-reviewer | \`code-review.md\` | \`SECURITY_REVIEW\` |
| \`SECURITY_REVIEW\` | security-reviewer | \`security-review.md\` | \`FINAL_AUDIT\` |
| \`FINAL_AUDIT\` | workflow-operator + delivery-auditor | \`final-report.md\`, \`delivery-audit.md\` | \`COMPLETED\` |

### 5.1 Requirements analysis and validation

The requirements analyst inspects the request and relevant existing behavior, then writes \`requirements.md\`.

The specification should cover the problem, user outcomes, scope and non-goals, actors and journeys, functional/non-functional requirements, observable acceptance criteria, edge cases, dependencies, assumptions, and open questions.

The requirements reviewer is a separate agent. It checks completeness, testability, traceability to the request, scope boundaries, security/privacy concerns, and unresolved product decisions. It does not rewrite the requirements on behalf of the author.

- PASS advances to \`ARCHITECTURE_DESIGN\`.
- FAIL archives the review report, resets downstream artifacts, and returns to \`REQUIREMENTS_ANALYSIS\`.
- After a failed review, the findings are supplied to the requirements analyst on the next attempt.

### 5.2 Architecture design and validation

The solution architect inspects the actual eShop codebase: service boundaries, Aspire topology, persistence, APIs/events, relevant UI/client layers, tests, and existing conventions.

The proposal in \`architecture.md\` should explain current-state findings, affected components, proposed design and data flow, contracts, alternatives, failure modes, security/privacy, observability, compatibility, rollout, and rollback.

The architecture reviewer independently checks the proposal against the repository and approved requirements. It must distinguish observed code facts from proposed design decisions.

- PASS advances to \`PLANNING\`.
- FAIL returns to \`ARCHITECTURE_DESIGN\` and invalidates downstream design/plan/implementation evidence.

A material change to service boundaries, contracts, ownership, or runtime topology may need the dedicated \`/architecture-change\` workflow rather than being treated as an ordinary feature.

### 5.3 Implementation planning and validation

The planner writes \`plan.md\` with small ordered tasks, target projects/files, dependencies, task acceptance checks, test strategy, risks, and rollout/rollback notes.

The plan reviewer checks that the implementation is executable, maps requirements to tasks and tests, handles dependencies safely, and does not introduce unapproved scope. Parallel work should not be assigned to agents that would edit the same files concurrently.

- PASS advances to \`IMPLEMENTATION\`.
- FAIL returns to \`PLANNING\`; the planner receives the findings and revises the plan.

### 5.4 Implementation

The .NET engineer follows the validated plan. It must inspect the relevant code before editing, preserve existing conventions, keep changes scoped, add/update automated tests, and document changed files and limitations in \`implementation-summary.md\`.

If implementation reveals a material design or scope change, it must stop rather than silently changing the approved direction. The operator should report the blocker and route the work back through the appropriate design/requirements workflow.

When implementation is ready, it advances to \`TESTING\`.

### 5.5 Testing and QA

The QA engineer tests the actual implementation against the acceptance criteria. It should begin with focused tests and then run broader repository-supported checks relevant to the change.

Documented repository commands include:

\`\`\`bash
dotnet test --solution eShop.Web.slnf
\`\`\`

For browser journeys, the repository README documents:

\`\`\`bash
npm ci
npx playwright install chromium
npm run test:e2e
\`\`\`

Playwright starts the Aspire AppHost and requires a working container runtime. The agent must verify prerequisites and relevance before installing dependencies or launching infrastructure. Do not run external/shared-environment commands without appropriate authorization.

The \`test-results.md\` report must record exact commands, exit codes, test counts, output summaries, acceptance-criteria coverage, failures, and skipped checks with reasons. A skipped check is not a pass.

- PASS advances to \`CODE_REVIEW\`.
- FAIL returns to \`IMPLEMENTATION\` and invalidates the previous test/review/final evidence.

### 5.6 Independent code review

The code reviewer is not the implementation agent. It inspects the actual diff against the requirements, architecture, and plan.

It looks for correctness defects, regressions, missing tests, contract incompatibility, concurrency/resilience problems, maintainability issues, and scope drift. Findings should include severity and file/line references where possible.

- PASS advances to \`SECURITY_REVIEW\`.
- FAIL returns to \`IMPLEMENTATION\`.

The reviewer reports findings; it must not implement fixes itself.

### 5.7 Independent security review

The security reviewer independently checks the changed implementation and trust boundaries. Relevant concerns include authentication/authorization, resource ownership, input validation, sensitive data exposure, secrets/configuration, dependency risks, logging, abuse cases, and operational security.

The \`security-review.md\` report records what was actually checked, findings, residual risks, and checks not performed. It must not claim that a scan or control verification occurred when it did not.

- PASS advances to \`FINAL_AUDIT\`.
- FAIL returns to \`IMPLEMENTATION\`.

After any implementation change, QA and both independent reviews must be rerun. Earlier PASS reports cannot be reused for a modified diff.

### 5.8 Final report and delivery audit

The workflow operator prepares \`final-report.md\` by reconciling the request, requirements, architecture, plan, implementation summary, test results, and reviews.

The delivery auditor is another independent agent. It checks the actual diff and supporting evidence rather than trusting summaries. It verifies requirements-to-code-to-test traceability, test claims, review findings/dispositions, skipped checks, residual risks, and truthful release status.

- PASS advances the state to \`COMPLETED\`.
- FAIL archives/reset the affected evidence and returns the work item to \`IMPLEMENTATION\`.

Completion means the workflow evidence gates passed. It does not mean the feature was committed, pushed, merged, deployed, or accepted in a production environment.

## 6. Work-item artifacts

All records are stored under:

\`\`\`text
.claude/work-items/<work-item-id>/
├── request.md
├── workflow.json
├── requirements.md
├── requirements-review.md
├── architecture.md
├── architecture-review.md
├── plan.md
├── plan-review.md
├── implementation-summary.md
├── test-results.md
├── code-review.md
├── security-review.md
├── final-report.md
├── delivery-audit.md
└── evidence-history/
    └── <timestamp>-<failed-state>/
        └── archived gate artifacts
\`\`\`

The exact folder contents depend on how far the work item progressed. Templates are copied during initialization. The \`workflow.json\` records the workflow type, current state, timestamps, transitions, and history.

Do not edit \`workflow.json\` manually. Do not delete \`evidence-history/\`; it contains the historical reports that explain why a gate failed and what was reset.

## 7. Monitoring and inspecting a run

While a Dynamic Workflow is running, use:

\`\`\`text
/workflows
\`\`\`

This shows the workflow runtime's current executions and available controls. A dynamic workflow that is paused, stopped, or interrupted while still in progress can be resumed from the same Claude Code session using the runtime's resume controls.

The Python CLI is the durable source of truth for the work-item state. From the repository root, inspect it with:

\`\`\`bash
python3 .claude/scripts/workflow.py status --id <work-item-id>
\`\`\`

Useful inspection commands:

\`\`\`bash
# See the current branch and uncommitted changes
git status --short --branch

# Show the active work-item state and recorded history summary
python3 .claude/scripts/workflow.py status --id <work-item-id>

# List generated evidence for the work item
find .claude/work-items/<work-item-id> -maxdepth 3 -type f -print | sort

# Inspect the latest transition/approval-independent state history
python3 - <<'PY'
import json
from pathlib import Path

path = Path(".claude/work-items/<work-item-id>/workflow.json")
data = json.loads(path.read_text(encoding="utf-8"))
print("state:", data["state"])
for event in data.get("history", []):
    print(event["at"], event["event"], event["from"], "->", event["to"], event.get("note", ""))
PY
\`\`\`

Replace \`<work-item-id>\` with the actual directory name. If the ID contains shell-special characters, quote it; the state machine itself only accepts lowercase letters, digits, and hyphens.

## 8. Retry policy and failure recovery

The coordinator uses bounded retries:

| Loop | Maximum attempts/rounds |
|---|---:|
| Requirements author + reviewer | 3 |
| Architecture author + reviewer | 3 |
| Plan author + reviewer | 3 |
| Implementation + QA + code review + security review + final audit | 3 rounds |

The limits prevent an agent loop from running indefinitely. They are not a guarantee that a feature will pass within the limit.

### Expected recovery

| Failure | State after CLI processing | Next owner |
|---|---|---|
| Requirements reviewer FAIL | \`REQUIREMENTS_ANALYSIS\` | Requirements analyst |
| Architecture reviewer FAIL | \`ARCHITECTURE_DESIGN\` | Solution architect |
| Plan reviewer FAIL | \`PLANNING\` | Planner |
| QA FAIL | \`IMPLEMENTATION\` | .NET engineer |
| Code review FAIL | \`IMPLEMENTATION\` | .NET engineer |
| Security review FAIL | \`IMPLEMENTATION\` | .NET engineer |
| Delivery audit FAIL | \`IMPLEMENTATION\` | .NET engineer |

Failed gate reports are archived before the active report is reset from its template. Downstream PASS artifacts are reset so a later stage cannot accidentally rely on evidence for an older version of the implementation.

### When the orchestrator returns BLOCKED

BLOCKED means the coordinator deliberately ended because it could not safely continue. Typical reasons include:

- The working tree was not clean.
- The request belongs to bug-fix, refactoring, or architecture-change.
- A required product/security/architecture decision is missing.
- An agent failed or returned an unsupported status.
- The agent's claimed state did not match the Python ledger.
- A retry limit was exhausted.
- Required evidence could not be collected.

Inspect the returned work-item ID and the CLI status:

\`\`\`bash
python3 .claude/scripts/workflow.py status --id <work-item-id>
\`\`\`

A BLOCKED invocation is finished; rerunning the slash command with the same work-item ID does not resume it, and existing work-item IDs are not overwritten. Resolve the blocker, then continue manually from the owning phase with the specialist agent and workflow CLI, or create a new work item that explicitly references the previous one.

This is different from a dynamic workflow that is merely paused, stopped, or interrupted while still running. Such a run can be resumed through \`/workflows\` in the same Claude Code session.

### Manual state transition

Only use manual transitions after inspecting the current state and artifact. The state machine permits one validated transition at a time:

\`\`\`bash
python3 .claude/scripts/workflow.py advance \
  --id <work-item-id> \
  --note "Requirements were corrected after independent review."
\`\`\`

The CLI rejects missing or invalid required artifacts and checks gate report result markers. Never edit \`workflow.json\` to force a transition or mark a result as passed.

## 9. Testing the orchestration engine itself

The repository has two separate test suites.

### Python state-machine tests

\`\`\`bash
python3 -m py_compile .claude/scripts/workflow.py
python3 -m unittest discover -s .claude/tests -v
\`\`\`

These tests verify workflow definitions, lifecycle progression, approval behavior in supervised workflows, artifact validation, and autonomous PASS/FAIL state routing and evidence archival.

### Node orchestration control-flow tests

\`\`\`bash
node .claude/scripts/validate_dynamic_workflow.mjs
node --test .claude/tests/test_orchestration.mjs
\`\`\`

These tests parse the dynamic workflow in its expected asynchronous execution context and run the coordinator with mocked subagents. They verify the coordinator's success path, QA remediation loop, state mismatch handling, and conversion of agent runtime exceptions into blockers.

These are engine/control-flow tests. They do **not** execute Claude's actual agent runtime and do not prove that the configured agents can complete a real feature request. Run a small real feature as an integration/pilot test before relying on the autonomous workflow for high-impact changes.

## 10. Cost, permissions, and operational considerations

Each specialist invocation consumes model usage. A failed requirements, architecture, plan, test, or review stage can trigger additional calls. Keep initial pilot features narrow and inspect the resulting artifacts and diff.

Claude Code permissions still control file access, shell commands, and external operations. Approve only operations appropriate for the feature and environment. Do not configure broad permission bypass merely to make the workflow "fully autonomous".

The workflow does not perform the GitHub release process. Once it reaches \`COMPLETED\`, inspect the final report and actual Git diff. Then follow the normal contribution process for commits, pushes, PR creation, review, merge, and deployment, each with its own authorization.

Never store secrets, access tokens, private keys, production datasets, or sensitive customer information in work-item Markdown, prompts, agent logs, or generated reports.

## 11. Completion checklist

Before accepting a completed autonomous run, verify:

- [ ] The work item has the expected \`autonomous-feature-development\` workflow type.
- [ ] The feature branch is separate from the orchestration/framework branch.
- [ ] Requirements and acceptance criteria are clear and independently validated.
- [ ] Architecture claims refer to inspected eShop source and are independently validated.
- [ ] The plan is complete, sequenced, and independently validated.
- [ ] Implementation summary matches the actual diff.
- [ ] Test commands, exit codes, test counts, and skipped checks are recorded accurately.
- [ ] Code review and security review were performed by separate reviewer agents.
- [ ] Any FAIL result caused remediation and fresh downstream validation.
- [ ] The final report and independent delivery audit agree with the actual evidence.
- [ ] CLI status reports \`COMPLETED\`.
- [ ] No commit, push, PR, merge, or deployment is assumed to have occurred.

## 12. Quick reference

\`\`\`bash
# Check out the orchestration framework branch (once)
git fetch origin
git switch --track origin/agentic/autonomous-orchestration-engine

# Start Claude Code from the repository root
claude
\`\`\`

Then invoke:

\`\`\`text
/autonomous-feature-development <clear feature request>
\`\`\`

Monitor:

\`\`\`text
/workflows
\`\`\`

Inspect state after completion or a blocker:

\`\`\`bash
python3 .claude/scripts/workflow.py status --id <work-item-id>
git status --short --branch
\`\`\`

For the supervised alternative, use \`/feature-development <feature request>\`. That workflow retains its explicit human approval checkpoints.
