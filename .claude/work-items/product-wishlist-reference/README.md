# Product Wishlist — Supervised Reference Work Item

> **Reference snapshot — not an execution transcript.** The feature code is committed on this branch, but the supervised Claude Code workflow, specialist agents, Python workflow CLI, tests, and human approval gates were not executed here.

This work item documents the device-local MAUI wishlist implementation and maps it to the supervised `feature-development` lifecycle.

## Current status

| Field | Value |
|---|---|
| Workflow | `feature-development` |
| State | `INTAKE` |
| Record type | `reference-snapshot` |
| Execution status | `NOT_EXECUTED` |
| Coordinator / specialist agents | `NOT_INVOKED` |
| Unit tests / platform build | `NOT_RUN` |
| Code / security review | `NOT_RUN` |
| Human approvals | None recorded |

No phase completion, review disposition, test result, or approval is claimed.

## Work-item artifacts

| Artifact | Purpose |
|---|---|
| [request.md](request.md) | Original feature request and scope boundary |
| [requirements.md](requirements.md) | Functional/non-functional requirements, acceptance criteria, edge cases |
| [architecture.md](architecture.md) | MAUI MVVM design, Preferences persistence, alternatives, privacy boundary |
| [plan.md](plan.md) | Ordered implementation and validation plan |
| [implementation-summary.md](implementation-summary.md) | Actual changed application/test files and delivered behavior |
| [test-results.md](test-results.md) | Test commands, coverage and explicit NOT_RUN result |
| [code-review.md](code-review.md) | Independent code-review status and outstanding checks |
| [security-review.md](security-review.md) | Privacy/data-scope assessment and outstanding security review |
| [final-report.md](final-report.md) | Preliminary delivery summary and release limitations |
| [provenance.md](provenance.md) | How the reference artifacts were assembled and what was not executed |
| [execution-status.md](execution-status.md) | Explicit invocation/test/approval status |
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

- [Supervised feature walkthrough](../../tutorials/examples/product-wishlist.md)
- [Autonomous counterpart branch](https://github.com/andreigann/eShop/tree/demo/autonomous-product-wishlist)
- [Supervised framework branch](https://github.com/andreigann/eShop/tree/agentic/workflow-foundation)

## Replaying a genuine supervised workflow

Use a clean worktree based on `agentic/workflow-foundation`, not this already-implemented demo branch. Start Claude Code and invoke the feature-development workflow with the request in [request.md](request.md). Use a new work-item ID such as `product-wishlist-run-01`. Inspect the generated evidence and record explicit human decisions at the approval gates. Do not copy approvals into this reference snapshot.
