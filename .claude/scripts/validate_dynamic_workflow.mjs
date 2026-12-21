import { readFile } from "node:fs/promises";

const workflowPath = new URL("../workflows/autonomous-feature-development.js", import.meta.url);
const source = await readFile(workflowPath, "utf8");

// Claude dynamic workflows expose metadata as an ES module export, but execute
// the remaining workflow body in a managed async context that allows top-level
// return. Parse it as a function body rather than as an ordinary Node module.
const body = source.replace(/^export\s+const\s+meta\s*=\s*\{[\s\S]*?\};\s*/, "");
if (body === source) {
  throw new Error("Dynamic workflow metadata export was not found.");
}

const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
new AsyncFunction("args", "agent", "phase", body);
console.log("Dynamic workflow body parsed successfully in workflow execution context.");
