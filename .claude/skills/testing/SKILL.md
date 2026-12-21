---
name: testing
description: Plan and run evidence-based tests for an eShop feature using existing project conventions and documented repository commands.
---

# Testing

1. Read the repository testing rules and inspect the existing tests for affected projects.
2. Map each acceptance criterion to an automated test or explicitly documented manual check.
3. Run focused tests first; broaden to solution tests as appropriate.
4. Confirm prerequisites before running Aspire or Playwright. Do not silently install tools or launch external infrastructure.
5. Record exact commands, exit codes, test counts, failures, and skipped checks.
6. Set the first line of test-results.md to Result: PASS or Result: FAIL only after validation.
7. Never edit production code as part of the QA role.
