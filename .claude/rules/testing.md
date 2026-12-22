# Testing Rules

- Every behavior change requires appropriate automated tests.
- Use the existing test project and framework patterns; inspect before adding new test infrastructure.
- Run the narrowest relevant tests first, then the documented solution-level test command when practical.
- The README documents dotnet test --solution eShop.Web.slnf. Confirm the SDK and command are available before running.
- Playwright E2E uses npm ci, Chromium installation, and npm run test:e2e; it starts Aspire and requires a working container runtime.
- Record exact commands, exit codes, scope, failures, and skipped checks in the work item.
- Do not report skipped tests as passed. Do not fabricate coverage or test counts.
- Root Directory.Build.props enables TreatWarningsAsErrors; do not suppress warnings merely to make validation pass.
