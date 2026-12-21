import { readFile } from "node:fs/promises";

const workflowPath = new URL("../workflows/autonomous-feature-development.js", import.meta.url);
const source = await readFile(workflowPath, "utf8");

// Claude dynamic workflows expose metadata as an ES module export, but execute
// the remaining workflow body in a managed async context that allows top-level
// await and return. Parse it as an async function body, not as a regular module.
const metaMatch = source.match(/^export\s+const\s+meta\s*=\s*(\{[\s\S]*?\});\s*/);
if (!metaMatch) {
  throw new Error("Dynamic workflow metadata export was not found as the first statement.");
}

const meta = new Function("return (" + metaMatch[1] + ");")();
if (typeof meta.name !== "string" || !meta.name ||
    typeof meta.description !== "string" || !meta.description) {
  throw new Error("Dynamic workflow metadata must define a name and description.");
}

const body = source.slice(metaMatch[0].length);
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
new AsyncFunction("args", "agent", "phase", body);

const phaseCalls = [...body.matchAll(/\bphase\(\s*["']([^"']+)["']\s*\)/g)].map(match => match[1]);
if (Array.isArray(meta.phases)) {
  const declared = new Set(meta.phases);
  const missing = phaseCalls.filter(title => !declared.has(title));
  if (missing.length) {
    throw new Error("Workflow calls undeclared phases: " + [...new Set(missing)].join(", "));
  }
}

console.log("Dynamic workflow metadata, phase declarations, and async body validated.");
