import { readFile } from "node:fs/promises";

const workflowPath = new URL("../workflows/autonomous-feature-development.js", import.meta.url);
const source = await readFile(workflowPath, "utf8");

// The workflow runtime requires a literal metadata export as the first statement.
// Parse only the simple fields this repository uses; never evaluate PR-controlled metadata.
const metaMatch = source.match(/^export\s+const\s+meta\s*=\s*(\{[\s\S]*?\});\s*/);
if (!metaMatch) {
  throw new Error("Dynamic workflow metadata export was not found as the first statement.");
}

const metaBlock = metaMatch[1];
const nameMatch = metaBlock.match(/\bname\s*:\s*["']([^"']+)["']/);
const descriptionMatch = metaBlock.match(/\bdescription\s*:\s*["']([^"']+)["']/);
const phasesMatch = metaBlock.match(/\bphases\s*:\s*\[([\s\S]*?)\]/);
if (!nameMatch || !descriptionMatch) {
  throw new Error("Dynamic workflow metadata must define literal name and description strings.");
}

const body = source.slice(metaMatch[0].length);
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
new AsyncFunction("args", "agent", "phase", body);

if (phasesMatch) {
  const phaseBody = phasesMatch[1];
  const phaseResidue = phaseBody
    .replace(/["'][^"']*["']/g, "")
    .replace(/[\s,]/g, "");
  if (phaseResidue) {
    throw new Error("Dynamic workflow phase metadata must contain only string literals.");
  }
  const declared = new Set([...phaseBody.matchAll(/["']([^"']+)["']/g)].map(match => match[1]));
  const phaseCalls = [...body.matchAll(/\bphase\(\s*["']([^"']+)["']\s*\)/g)].map(match => match[1]);
  const missing = phaseCalls.filter(title => !declared.has(title));
  if (missing.length) {
    throw new Error("Workflow calls undeclared phases: " + [...new Set(missing)].join(", "));
  }
}

console.log("Dynamic workflow metadata, phase declarations, and async body validated.");
