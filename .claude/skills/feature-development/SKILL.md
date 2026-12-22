---
name: feature-development
description: Run the controlled, workflow-driven SDLC for a feature in this eShop repository, including documented human approval gates.
disable-model-invocation: true
---

# Feature Development

Execute the canonical process in `.claude/workflows/feature-development.md`. The user invokes this skill explicitly with `/feature-development`.

## Start
1. Treat the user's current request and arguments as the feature request. If the requested outcome is materially ambiguous, ask one focused question before starting.
2. Inspect `git status --short --branch`, the current branch, relevant source and tests, and the repository instructions. Do not overwrite pre-existing user changes.
3. Choose a short kebab-case work-item ID based on the feature name. If it already exists, choose a unique suffix rather than reusing it.
4. Initialize the work item:
   ```bash
   python3 .claude/scripts/workflow.py init --id <id> --title "<title>" --description "<one-line request>"
   python3 .claude/scripts/workspace.py init --id <id> --path "$PWD"
   ```
5. Read the created `request.md` and templates. Advance from INTAKE to REQUIREMENTS_ANALYSIS.

## Execute the phases
For every phase, use the relevant specialist agent, inspect its findings, and write the resulting artifact under the current work-item directory. The lead agent remains accountable for completeness and consistency.

### Requirements
- Delegate to `requirements-analyst`.
- Produce `requirements.md` with problem statement, scope, non-goals, user journeys, acceptance criteria, assumptions, dependencies, and open questions.
- Advance to REQUIREMENTS_APPROVAL.
- Present the requirements and ask for an explicit approval or requested changes. Do not continue until the user approves.
- Record approval only after the affirmative response:
  `python3 .claude/scripts/workflow.py approve --id <id> --stage requirements --decision approve --by "<approver>" --note "<decision context>"`
- Advance to ARCHITECTURE_DESIGN.

### Architecture
- Delegate to `solution-architect`.
- Inspect the actual eShop service boundaries, Aspire topology, persistence, API contracts, and relevant UI/client layers. Do not infer a target architecture from technologies in other projects.
- Produce `architecture.md` with current-state findings, proposed design, alternatives, interfaces/data contracts, failure modes, observability, security, rollout, and ADR recommendation.
- Advance to ARCHITECTURE_APPROVAL; present the proposal and wait for explicit human approval.
- Record approval with `--stage architecture`, then advance to PLANNING.

### Planning
- Delegate to `planner`.
- Produce `plan.md` with small ordered tasks, target files/projects, dependencies, tests, acceptance checks, risks, and rollback considerations.
- Advance to PLAN_APPROVAL; present the plan and wait for explicit human approval.
- Record approval with `--stage plan`, then advance to IMPLEMENTATION.

### Implementation
- Use dotnet-engineer for serial work in the primary workspace.
- When the approved plan contains independent tasks with disjoint file ownership, delegate bounded tasks to parallel-dotnet-engineer. Pass approved requirements, architecture and task-specific plan excerpts explicitly; do not assume generated work-item files exist in isolated worktrees.
- Parallel workers must start from the same clean primary HEAD. Do not parallelize tasks that depend on uncommitted worker output or other uncommitted code in the primary workspace. Use serial implementation when dependencies or file overlap make isolation unsafe.
- Register returned worktree paths, capture each hand-off, inspect the worker diff and tests, export its patch, and integrate accepted patches with .claude/scripts/workspace.py. Follow /workspace-management and .claude/rules/workspaces.md. Never let a worker write canonical workflow artifacts or advance workflow state.
- Keep the main agent responsible for integration and coherence. If patch integration reports a conflict or stale base, stop and resolve it explicitly; do not force the patch.
- After integration, inspect the combined primary diff and run all validation and reviews against that integrated workspace. Do not run QA or independent reviews on isolated worker branches.
- Follow the approved plan. If implementation reveals a material scope or architecture change, stop and return to the relevant approval gate; do not silently change the approved design.
- Add/update automated tests. Keep changes minimal and consistent with existing patterns.
- Produce implementation-summary.md from the integrated code, with changed files, behavior, tests added, migrations/configuration, and known limitations.
- Advance to TESTING.

### Testing
- Delegate test analysis/execution to `qa-engineer`.
- Start with focused tests, then run relevant repository checks. The README documents `dotnet test --solution eShop.Web.slnf`; Playwright browser journeys use `npm ci`, `npx playwright install chromium`, and `npm run test:e2e`, and require a working container runtime.
- Do not install dependencies, launch infrastructure, access external services, or run expensive tests without considering the user environment and applicable permissions.
- Write exact commands, exit codes, test counts, and relevant output summaries in `test-results.md`.
- Set its first-line result field to exactly `Result: PASS` or `Result: FAIL`. Advance. FAIL returns to IMPLEMENTATION; fix and repeat testing.

### Independent reviews
- Delegate to `code-reviewer`, which must not implement fixes. It reviews the actual diff against the approved requirements and plan.
- Write `code-review.md` with `Result: PASS` or `Result: FAIL`, findings by severity, file/line references, and disposition.
- Advance. A FAIL result returns to IMPLEMENTATION.
- After a passing code review, delegate to `security-reviewer` independently. Assess input validation, authentication/authorization, secrets, data exposure, dependency/configuration risks, logging, and abuse cases relevant to the change.
- Write `security-review.md` with `Result: PASS` or `Result: FAIL`, findings, and residual risks.
- Advance. A FAIL result returns to IMPLEMENTATION; after remediation rerun tests and both reviews.

### Final approval
- Produce `final-report.md` summarizing delivered behavior, changed areas, validation, review outcomes, residual risks, and any omitted checks.
- Advance to FINAL_APPROVAL.
- Present the final evidence and request explicit human approval. Record it with `--stage release`.
- Advance to COMPLETED and report the work-item path and final state.

## State machine rules
- Use `python3 .claude/scripts/workflow.py status --id <id>` to inspect state.
- Use `python3 .claude/scripts/workflow.py advance --id <id>` for every transition.
- Never edit `workflow.json` manually, skip a state, invent a PASS result, or record approval on behalf of the user.
- When a user rejects a gate, record the rejection using the appropriate `approve --decision reject` command, then revise the artifact and repeat that phase.
- Do not commit, push, create a PR, merge, deploy, or change shared infrastructure without separate explicit authorization.
