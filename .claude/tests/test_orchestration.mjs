import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

const workflowUrl = new URL("../workflows/autonomous-feature-development.js", import.meta.url);
const source = await readFile(workflowUrl, "utf8");
const metaMatch = source.match(/^export\s+const\s+meta\s*=\s*(\{[\s\S]*?\});\s*/);
assert.ok(metaMatch, "dynamic workflow must start with its metadata export");
const workflowBody = source.slice(metaMatch[0].length);
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const workflow = new AsyncFunction("args", "agent", "phase", workflowBody);

function result(status, currentState, extra = {}) {
  return {
    status,
    summary: status + " at " + currentState,
    workItemId: "test-wishlist",
    currentState,
    findings: [],
    ...extra
  };
}

function successfulQueues() {
  return {
    "workflow-operator": [
      result("READY", "REQUIREMENTS_ANALYSIS", { branch: "feature/test-wishlist" }),
      result("READY", "FINAL_AUDIT")
    ],
    "requirements-analyst": [result("READY", "REQUIREMENTS_VALIDATION")],
    "requirements-reviewer": [result("PASS", "ARCHITECTURE_DESIGN")],
    "solution-architect": [result("READY", "ARCHITECTURE_VALIDATION")],
    "architecture-reviewer": [result("PASS", "PLANNING")],
    "planner": [result("READY", "PLAN_VALIDATION")],
    "plan-reviewer": [result("PASS", "IMPLEMENTATION")],
    "dotnet-engineer": [result("READY", "TESTING")],
    "qa-engineer": [result("PASS", "CODE_REVIEW")],
    "code-reviewer": [result("PASS", "SECURITY_REVIEW")],
    "security-reviewer": [result("PASS", "FINAL_AUDIT")],
    "delivery-auditor": [result("COMPLETED", "COMPLETED")]
  };
}

function createAgent(queues) {
  const calls = [];
  const agent = async (prompt, options = {}) => {
    const name = options.agentType;
    calls.push({ name, label: options.label, prompt });
    const queue = queues[name];
    assert.ok(queue && queue.length > 0, "unexpected or repeated subagent invocation: " + name);
    return queue.shift();
  };
  return { agent, calls };
}

async function run(queues, args = { request: "Add product wishlist functionality" }) {
  const { agent, calls } = createAgent(queues);
  const phases = [];
  const output = await workflow(args, agent, title => phases.push(title));
  return { output, calls, phases, queues };
}

test("orchestrates a complete feature through independent gates and final audit", async () => {
  const { output, calls, phases, queues } = await run(successfulQueues());

  assert.equal(output.status, "COMPLETED");
  assert.equal(output.currentState, "COMPLETED");
  assert.equal(output.workItemId, "test-wishlist");
  assert.match(output.releaseActions, /No commit, push, pull request, merge, or deployment/);
  assert.deepEqual(phases, [
    "Bootstrap",
    "Requirements",
    "Architecture",
    "Planning",
    "Implementation and verification",
    "Final audit"
  ]);
  assert.equal(calls.length, 13);
  assert.ok(Object.values(queues).every(queue => queue.length === 0));
});

test("retries implementation after a failed QA gate and then completes", async () => {
  const queues = successfulQueues();
  queues["dotnet-engineer"].push(result("READY", "TESTING"));
  queues["qa-engineer"] = [
    result("FAIL", "IMPLEMENTATION", { findings: ["Acceptance criterion AC-3 failed."] }),
    result("PASS", "CODE_REVIEW")
  ];

  const { output, calls, queues: remaining } = await run(queues);

  assert.equal(output.status, "COMPLETED");
  assert.equal(calls.filter(call => call.name === "dotnet-engineer").length, 2);
  assert.equal(calls.filter(call => call.name === "qa-engineer").length, 2);
  assert.ok(calls.some(call =>
    call.name === "dotnet-engineer" && call.prompt.includes("Acceptance criterion AC-3 failed.")
  ));
  assert.ok(Object.values(remaining).every(queue => queue.length === 0));
});

test("blocks when an agent response does not match the state-machine ledger", async () => {
  const queues = successfulQueues();
  queues["requirements-analyst"] = [result("READY", "ARCHITECTURE_DESIGN")];

  const { output, calls } = await run(queues);

  assert.equal(output.status, "BLOCKED");
  assert.equal(output.currentState, "ARCHITECTURE_DESIGN");
  assert.ok(output.findings.some(item => item.includes("Expected workflow state: REQUIREMENTS_VALIDATION")));
  assert.equal(calls.filter(call => call.name === "requirements-reviewer").length, 0);
});

test("converts an unrecoverable subagent error into a blocker", async () => {
  const calls = [];
  const agent = async (prompt, options = {}) => {
    calls.push(options.agentType);
    throw new Error("simulated agent runtime failure");
  };
  const phases = [];
  const output = await workflow(
    { request: "Add a bounded feature" },
    agent,
    title => phases.push(title)
  );

  assert.equal(output.status, "BLOCKED");
  assert.equal(output.currentState, "UNKNOWN");
  assert.ok(output.findings.some(item => item.includes("simulated agent runtime failure")));
  assert.deepEqual(calls, ["workflow-operator"]);
});
