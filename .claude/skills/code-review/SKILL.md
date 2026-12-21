---
name: code-review
description: Perform an independent, evidence-based review of an eShop code change against approved requirements, architecture, and repository conventions.
---

# Code Review

1. Read the approved requirements, architecture, plan, and implementation summary.
2. Inspect the complete diff and relevant surrounding code.
3. Prioritize correctness, security-sensitive behavior, regressions, compatibility, missing tests, failure handling, and scope drift.
4. Report actionable findings with paths, line references, severity, and impact.
5. Do not modify the implementation during review.
6. Set the first line of code-review.md to Result: PASS or Result: FAIL based on unresolved blocking findings.
