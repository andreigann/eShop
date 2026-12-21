export const meta = {
  name: "autonomous-feature-development",
  description: "Run the eShop feature lifecycle autonomously with specialist agents, independent validation, bounded remediation, and a durable workflow ledger.",
  phases: [
    "Bootstrap",
    "Requirements",
    "Architecture",
    "Planning",
    "Implementation and verification",
    "Final audit"
  ]
};

const MAX_ANALYSIS_ATTEMPTS = 3;
const MAX_IMPLEMENTATION_ROUNDS = 3;

const RESULT_SCHEMA = {
  type: "object",
  required: ["status", "summary", "workItemId", "currentState", "findings"],
  properties: {
    status: {
      type: "string",
      enum: ["READY", "PASS", "FAIL", "BLOCKED", "COMPLETED"]
    },
    summary: { type: "string" },
    workItemId: { type: "string" },
    currentState: { type: "string" },
    branch: { type: "string" },
    findings: {
      type: "array",
      items: { type: "string" }
    }
  }
};

function normalizedRequest() {
  if (typeof args === "string") return args.trim();
  if (args && typeof args.request === "string") return args.request.trim();
  return "";
}

function requestedWorkItemId() {
  if (!args || typeof args === "string") return "";
  const supplied = args.workItemId || args.id || "";
  return typeof supplied === "string" ? supplied.trim() : "";
}

function makeWorkItemId(request) {
  const raw = requestedWorkItemId() || request;
  const slug = raw.toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 60)
    .replace(/-+$/g, "");
  return slug || "feature-request";
}

async function dispatch(agentType, label, prompt) {
  try {
    const result = await agent(prompt, {
      agentType,
      label,
      schema: RESULT_SCHEMA
    });
    return result || {
      status: "BLOCKED",
      summary: "The agent returned no structured result (stopped, unavailable, or unrecoverable runtime error).",
      workItemId: "",
      currentState: "UNKNOWN",
      findings: ["Inspect the workflow run and agent transcript before resuming."]
    };
  } catch (error) {
    return {
      status: "BLOCKED",
      summary: "The agent call failed before returning a validated result.",
      workItemId: "",
      currentState: "UNKNOWN",
      findings: [String(error).slice(0, 1000)]
    };
  }
}

function isBlocked(result) {
  return !result || result.status === "BLOCKED";
}

function outcome(result) {
  return {
    status: result && result.status ? result.status : "BLOCKED",
    summary: result && result.summary ? result.summary : "No summary was returned.",
    workItemId: result && result.workItemId ? result.workItemId : "",
    currentState: result && result.currentState ? result.currentState : "UNKNOWN",
    branch: result && result.branch ? result.branch : "",
    findings: result && Array.isArray(result.findings) ? result.findings : []
  };
}

function requireState(result, expectedState, stageLabel) {
  const normalized = outcome(result);
  if (normalized.currentState !== expectedState) {
    return {
      ...normalized,
      status: "BLOCKED",
      summary: stageLabel + " did not leave the workflow in the expected state.",
      findings: [
        ...(normalized.findings || []),
        "Expected workflow state: " + expectedState,
        "Actual workflow state: " + normalized.currentState
      ]
    };
  }
  return result;
}

function stopResult(result, workItemId, branch) {
  const normalized = outcome(result);
  return {
    ...normalized,
    workItemId: normalized.workItemId || workItemId,
    branch: normalized.branch || branch,
    resumable: false,
    nextAction: "This invocation ended at a deliberate blocker. Inspect the work item and current state, resolve the blocker, then continue manually from the owning phase with its specialist agent and workflow CLI. Do not rerun this command with the same work-item ID; a new invocation initializes a new work item. Paused/stopped dynamic runs can be resumed separately from /workflows in the same Claude Code session."
  };
}

function stagePrompt(role, workItemId, request, attempt, feedback) {
  return [
    "AUTONOMOUS FEATURE WORKFLOW — " + role,
    "Work item: " + workItemId,
    "Original request: " + request,
    "Attempt: " + attempt + " of " + MAX_ANALYSIS_ATTEMPTS,
    "Current state and required artifact are recorded in .claude/work-items/" + workItemId + "/workflow.json.",
    feedback ? "Feedback from the independent validator:\n" + JSON.stringify(feedback) : "No prior validator findings.",
    "Follow your specialist agent definition. Inspect the work item and relevant repository source; do not invent facts.",
    "Complete only your assigned phase and write only the phase artifact specified by your agent definition.",
    "In this autonomous workflow, after the artifact is complete, run the documented workflow CLI advance command and verify the resulting status. Never call the human approve command.",
    "Return structured JSON matching the required schema. Use READY for an authoring phase, PASS or FAIL for a validation phase, and BLOCKED when a safe/evidence-based result cannot be produced. Include actionable findings and the actual current state."
  ].join("\n\n");
}

async function authorAndValidate(workItemId, request, authorType, reviewerType, authorLabel, reviewerLabel, authorRole, reviewerRole, authorState, validationState, passState, failState, priorFeedback) {
  let feedback = priorFeedback || [];
  for (let attempt = 1; attempt <= MAX_ANALYSIS_ATTEMPTS; attempt++) {
    const authorResult = await dispatch(
      authorType,
      authorLabel + " — attempt " + attempt,
      stagePrompt(authorRole, workItemId, request, attempt, feedback)
    );
    if (isBlocked(authorResult) || authorResult.status !== "READY") {
      return { result: authorResult, passed: false };
    }
    const verifiedAuthor = requireState(authorResult, validationState, authorLabel);
    if (verifiedAuthor !== authorResult) {
      return { result: verifiedAuthor, passed: false };
    }

    const reviewerResult = await dispatch(
      reviewerType,
      reviewerLabel + " — attempt " + attempt,
      stagePrompt(reviewerRole, workItemId, request, attempt, feedback) +
        "\n\nReview the artifact independently. Do not repair or rewrite the author's artifact. A FAIL result must include specific corrections."
    );
    if (isBlocked(reviewerResult)) {
      return { result: reviewerResult, passed: false };
    }
    if (reviewerResult.status === "PASS") {
      const verifiedPass = requireState(reviewerResult, passState, reviewerLabel);
      if (verifiedPass !== reviewerResult) {
        return { result: verifiedPass, passed: false };
      }
      return { result: reviewerResult, passed: true };
    }
    if (reviewerResult.status === "FAIL") {
      const verifiedFail = requireState(reviewerResult, failState, reviewerLabel);
      if (verifiedFail !== reviewerResult) {
        return { result: verifiedFail, passed: false };
      }
    }
    if (reviewerResult.status !== "FAIL") {
      return {
        result: {
          ...reviewerResult,
          status: "BLOCKED",
          summary: "Validator returned an unsupported status; refusing to advance."
        },
        passed: false
      };
    }
    feedback = reviewerResult.findings || [reviewerResult.summary || "Independent validation failed."];
  }

  return {
    result: {
      status: "BLOCKED",
      summary: "The analysis/approval loop reached its bounded retry limit. The work item remains at the owning authoring phase.",
      workItemId,
      currentState: authorState,
      findings: feedback
    },
    passed: false
  };
}

const request = normalizedRequest();
if (!request) {
  return {
    status: "BLOCKED",
    summary: "A feature request is required. Invoke /autonomous-feature-development followed by a clear feature description.",
    workItemId: "",
    currentState: "NOT_STARTED",
    findings: ["No feature request was supplied."]
  };
}

const proposedId = makeWorkItemId(request);

phase("Bootstrap");
const bootstrap = await dispatch(
  "workflow-operator",
  "Preflight and initialize work item",
  [
    "Bootstrap one autonomous eShop feature work item.",
    "Requested work-item ID: " + proposedId,
    "Feature request: " + request,
    "Classify the request and verify it is a bounded feature request. If it is a bug, behavior-preserving refactor, material architecture change, materially ambiguous product requirement, or security/privacy decision that requires a human, return BLOCKED and explain the correct route/question.",
    "Inspect git status and branch. Preserve all existing changes. If dirty, stop. Continue only on a dedicated task branch with a recognized prefix (feature/, bugfix/, refactor/, architecture/). If on main/master/default or an agentic/ framework branch, create a new local feature/<id> branch from the current commit after confirming the tree is clean. If that local branch exists, choose a unique suffix; never switch to or overwrite it. Never push.",
    "Choose a unique work-item ID if the generated ID already exists. Initialize using workflow.py with --workflow autonomous-feature-development, then advance INTAKE to REQUIREMENTS_ANALYSIS. Verify status.",
    "Do not edit application code. Do not commit, push, create a pull request, merge, or deploy.",
    "Return structured JSON with status READY or BLOCKED, actual workItemId, branch, currentState, summary, and findings."
  ].join("\n\n")
);
if (isBlocked(bootstrap) || bootstrap.status !== "READY" || !bootstrap.workItemId) {
  return stopResult(bootstrap, proposedId, "");
}
const verifiedBootstrap = requireState(bootstrap, "REQUIREMENTS_ANALYSIS", "Bootstrap");
if (verifiedBootstrap !== bootstrap) return stopResult(verifiedBootstrap, proposedId, "");
const workItemId = bootstrap.workItemId;
const branch = bootstrap.branch || "";

phase("Requirements");
const requirements = await authorAndValidate(
  workItemId, request,
  "requirements-analyst", "requirements-reviewer",
  "Draft requirements", "Independent requirements validation",
  "Produce requirements.md", "Validate requirements.md independently",
  "REQUIREMENTS_ANALYSIS", "REQUIREMENTS_VALIDATION", "ARCHITECTURE_DESIGN", "REQUIREMENTS_ANALYSIS", []
);
if (!requirements.passed) return stopResult(requirements.result, workItemId, branch);

phase("Architecture");
const architecture = await authorAndValidate(
  workItemId, request,
  "solution-architect", "architecture-reviewer",
  "Design architecture", "Independent architecture validation",
  "Produce architecture.md", "Validate architecture.md against the repository and requirements",
  "ARCHITECTURE_DESIGN", "ARCHITECTURE_VALIDATION", "PLANNING", "ARCHITECTURE_DESIGN", []
);
if (!architecture.passed) return stopResult(architecture.result, workItemId, branch);

phase("Planning");
const planning = await authorAndValidate(
  workItemId, request,
  "planner", "plan-reviewer",
  "Create implementation plan", "Independent plan validation",
  "Produce plan.md", "Validate plan.md against requirements and architecture",
  "PLANNING", "PLAN_VALIDATION", "IMPLEMENTATION", "PLANNING", []
);
if (!planning.passed) return stopResult(planning.result, workItemId, branch);

phase("Implementation and verification");
let implementationFeedback = [];
for (let round = 1; round <= MAX_IMPLEMENTATION_ROUNDS; round++) {
  const implementer = await dispatch(
    "dotnet-engineer",
    "Implement approved plan — round " + round,
    stagePrompt("Implement the approved plan and produce implementation-summary.md", workItemId, request, round, implementationFeedback) +
      "\n\nDo not change approved requirements or architecture. Add/update tests. If the task requires a material design change or unsafe/external action, return BLOCKED without advancing."
  );
  if (isBlocked(implementer) || implementer.status !== "READY") {
    return stopResult(implementer, workItemId, branch);
  }
  const verifiedImplementation = requireState(implementer, "TESTING", "Implementation");
  if (verifiedImplementation !== implementer) return stopResult(verifiedImplementation, workItemId, branch);

  const qa = await dispatch(
    "qa-engineer",
    "Execute tests and record evidence — round " + round,
    stagePrompt("Run focused and repository-supported tests; write test-results.md with exact commands, outputs, exit codes, test counts, and skipped checks. Advance through the workflow CLI. The result is PASS only if the relevant evidence supports it.", workItemId, request, round, implementationFeedback)
  );
  if (isBlocked(qa)) return stopResult(qa, workItemId, branch);
  const qaExpectedState = qa.status === "PASS" ? "CODE_REVIEW" : "IMPLEMENTATION";
  const verifiedQa = requireState(qa, qaExpectedState, "QA");
  if (verifiedQa !== qa) return stopResult(verifiedQa, workItemId, branch);
  if (qa.status === "FAIL") {
    implementationFeedback = qa.findings || [qa.summary || "QA reported FAIL."];
    continue;
  }
  if (qa.status !== "PASS") return stopResult({
    ...qa, status: "BLOCKED", summary: "QA returned an unsupported status; refusing to continue."
  }, workItemId, branch);

  const codeReview = await dispatch(
    "code-reviewer",
    "Independent code review — round " + round,
    stagePrompt("Independently review the actual diff against the approved requirements, architecture and plan. Write code-review.md and advance through the workflow CLI. Do not implement fixes.", workItemId, request, round, implementationFeedback)
  );
  if (isBlocked(codeReview)) return stopResult(codeReview, workItemId, branch);
  const codeReviewExpectedState = codeReview.status === "PASS" ? "SECURITY_REVIEW" : "IMPLEMENTATION";
  const verifiedCodeReview = requireState(codeReview, codeReviewExpectedState, "Code review");
  if (verifiedCodeReview !== codeReview) return stopResult(verifiedCodeReview, workItemId, branch);
  if (codeReview.status === "FAIL") {
    implementationFeedback = codeReview.findings || [codeReview.summary || "Code review reported FAIL."];
    continue;
  }
  if (codeReview.status !== "PASS") return stopResult({
    ...codeReview, status: "BLOCKED", summary: "Code reviewer returned an unsupported status; refusing to continue."
  }, workItemId, branch);

  const securityReview = await dispatch(
    "security-reviewer",
    "Independent security review — round " + round,
    stagePrompt("Independently assess the changed implementation for security and privacy risks. Write security-review.md and advance through the workflow CLI. Do not implement fixes.", workItemId, request, round, implementationFeedback)
  );
  if (isBlocked(securityReview)) return stopResult(securityReview, workItemId, branch);
  const securityExpectedState = securityReview.status === "PASS" ? "FINAL_AUDIT" : "IMPLEMENTATION";
  const verifiedSecurity = requireState(securityReview, securityExpectedState, "Security review");
  if (verifiedSecurity !== securityReview) return stopResult(verifiedSecurity, workItemId, branch);
  if (securityReview.status === "FAIL") {
    implementationFeedback = securityReview.findings || [securityReview.summary || "Security review reported FAIL."];
    continue;
  }
  if (securityReview.status !== "PASS") return stopResult({
    ...securityReview, status: "BLOCKED", summary: "Security reviewer returned an unsupported status; refusing to continue."
  }, workItemId, branch);

  phase("Final audit");
  const report = await dispatch(
    "workflow-operator",
    "Assemble final delivery report",
    [
      "Prepare the final-report.md for autonomous feature work item " + workItemId + ".",
      "Read the request, requirements, architecture, plan, implementation summary, test results, code review, and security review.",
      "Record delivered behavior, actual changed files, validation evidence, independent review outcomes, residual risks, skipped checks, and exact uncommitted/unpushed/unmerged/undeployed status.",
      "Write only final-report.md. Do not write delivery-audit.md and do not advance the workflow; the independent auditor performs that gate.",
      "Return structured JSON with status READY, workItemId, currentState FINAL_AUDIT, summary, and findings."
    ].join("\n\n")
  );
  if (isBlocked(report) || report.status !== "READY") {
    return stopResult(report, workItemId, branch);
  }
  const verifiedReport = requireState(report, "FINAL_AUDIT", "Final report");
  if (verifiedReport !== report) return stopResult(verifiedReport, workItemId, branch);

  const audit = await dispatch(
    "delivery-auditor",
    "Independent delivery and evidence audit — round " + round,
    [
      stagePrompt("Independently audit the final delivery evidence and write delivery-audit.md. Verify test output and review findings rather than trusting summaries. Then advance the workflow CLI and verify status.", workItemId, request, round, implementationFeedback),
      "PASS must result in the CLI state COMPLETED. FAIL is expected to route the work item back to IMPLEMENTATION and archive/reset stale validation evidence.",
      "Return structured JSON with status COMPLETED when the CLI confirms completion, status FAIL when the gate failed, or BLOCKED for any inability to verify."
    ].join("\n\n")
  );
  if (isBlocked(audit)) return stopResult(audit, workItemId, branch);
  const auditExpectedState = audit.status === "COMPLETED" ? "COMPLETED" : "IMPLEMENTATION";
  const verifiedAudit = requireState(audit, auditExpectedState, "Delivery audit");
  if (verifiedAudit !== audit) return stopResult(verifiedAudit, workItemId, branch);
  if (audit.status === "COMPLETED" && audit.currentState === "COMPLETED") {
    return {
      status: "COMPLETED",
      summary: "Autonomous feature workflow completed. Requirements, architecture, plan, tests, independent reviews, and final evidence audit passed.",
      workItemId,
      currentState: "COMPLETED",
      branch,
      findings: [],
      releaseActions: "No commit, push, pull request, merge, or deployment was performed."
    };
  }
  if (audit.status === "FAIL") {
    implementationFeedback = audit.findings || [audit.summary || "Final evidence audit reported FAIL."];
    continue;
  }
  return stopResult({
    ...audit,
    status: "BLOCKED",
    summary: "Final auditor did not confirm the workflow COMPLETED state."
  }, workItemId, branch);
}

return {
  status: "BLOCKED",
  summary: "The implementation/review loop reached its bounded retry limit. The work item remains open for remediation; no release actions were performed.",
  workItemId,
  currentState: "IMPLEMENTATION",
  branch,
  findings: implementationFeedback
};
