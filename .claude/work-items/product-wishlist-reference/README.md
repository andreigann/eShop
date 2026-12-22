# Product Wishlist — Autonomous Reference Work Item

> **Reference snapshot — not a Dynamic Workflow transcript.** The feature code is committed on this branch, but the native Claude Code Dynamic Workflow runtime, specialist agents, Python workflow CLI, tests, and autonomous review gates were not executed here.

This work item documents the device-local MAUI wishlist implementation and maps it to the autonomous `autonomous-feature-development` lifecycle.

## Current status

| Field | Value |
|---|---|
| Workflow | `autonomous-feature-development` |
| State | `INTAKE` |
| Record type | `reference-snapshot` |
| Execution status | `NOT_EXECUTED` |
| Dynamic Workflow runtime | `NOT_INVOKED` |
| Specialist author/reviewer agents | `NOT_INVOKED` |
| Autonomous gate results | `NOT_RUN` |
| Unit tests / platform build | `NOT_RUN` |
| Delivery audit | `NOT_RUN` |
| Human approvals | None (routine approval gates are not part of this workflow) |

No agent verdict, retry, PASS/FAIL transition, test result, or completed audit is claimed.

## Work-item artifacts

| Artifact | Purpose |
|---|---|
| [request.md](request.md) | Feature request and explicit local-only boundary |
| [requirements.md](requirements.md) | Acceptance criteria, scope, and edge cases |
| [requirements-review.md](requirements-review.md) | Independent requirements-review status |
| [architecture.md](architecture.md) | MAUI MVVM design, persistence, alternatives, privacy boundary |
| [architecture-review.md](architecture-review.md) | Independent architecture-review status |
| [plan.md](plan.md) | Ordered implementation and validation plan |
| [plan-review.md](plan-review.md) | Independent plan-review status |
| [implementation-summary.md](implementation-summary.md) | Actual changed application/test files and delivered behavior |
| [test-results.md](test-results.md) | Test commands, coverage and explicit NOT_RUN result |
| [code-review.md](code-review.md) | Independent code-review status and outstanding checks |
| [security-review.md](security-review.md) | Privacy/data-scope assessment and outstanding security review |
| [final-report.md](final-report.md) | Preliminary delivery summary and release limitations |
| [delivery-audit.md](delivery-audit.md) | Final evidence-audit status |
| [provenance.md](provenance.md) | How the reference artifacts were assembled and what was not executed |
| [execution-status.md](execution-status.md) | Explicit runtime/agent/gate/test status |
| [workflow.json](workflow.json) | Machine-readable workflow metadata and state |

## Implementation mapping

The implementation is in the same branch:

- `src/ClientApp/Services/Wishlist/` — wishlist contract and Preferences-backed implementation.
- `src/ClientApp/ViewModels/CatalogItemViewModel.cs` — save/remove command and restored saved state.
- `src/ClientApp/ViewModels/WishlistViewModel.cs` — fetch saved Catalog products by ID.
- `src/ClientApp/Views/CatalogItemView.xaml` — detail-page action.
- `src/ClientApp/Views/WishlistView.xaml` — Wishlist page and empty state.
- `src/ClientApp/AppShell.xaml` / `MauiProgram.cs` — tab and dependency registration.
- `tests/ClientApp.UnitTests/` — service and view-model test source.

The wishlist is device/app-installation local, not account-scoped or synchronized. The Wishlist view fetches saved products by ID rather than filtering the paged catalog list.

## Related documentation

- [Autonomous feature walkthrough](../../tutorials/examples/product-wishlist.md)
- [Supervised counterpart branch](https://github.com/andreigann/eShop/tree/demo/supervised-product-wishlist)
- [Autonomous framework branch](https://github.com/andreigann/eShop/tree/agentic/autonomous-orchestration-engine)

## Replaying a genuine autonomous workflow

Use a clean worktree based on `agentic/autonomous-orchestration-engine`, not this already-implemented demo branch. Start Claude Code with Dynamic Workflow support enabled and invoke the autonomous feature workflow with the request in [request.md](request.md). Use a new work-item ID such as `product-wishlist-run-01`. Inspect the generated author/reviewer artifacts, bounded retry history, and delivery audit. Do not mark the reference snapshot's gates as passed.
