# Product wishlist — autonomous feature walkthrough

> **Reference walkthrough, not a Dynamic Workflow transcript.** The feature code is committed on this branch, but Claude Code's native Dynamic Workflow runtime and specialist agents were not executed here. The work-item folder is a retrospective reference snapshot; its reviewer and audit artifacts remain NOT_RUN.

## Feature overview

This demo adds a small wishlist to the eShop .NET MAUI client:

1. Open a product from the Catalog.
2. Tap **SAVE TO WISHLIST** in the product detail view.
3. Open the **WISHLIST** tab to see saved products.
4. Open a saved product and tap **REMOVE FROM WISHLIST** to remove it.
5. The saved product IDs survive app restarts because they are stored in the app's local Preferences.

The wishlist is **device-local**. It is not stored by the backend, synchronized across devices, or scoped to the signed-in customer. Anyone using the same app installation can see the saved list. This is a deliberate boundary for a small UI-focused demo, not a production account wishlist.

## Run the autonomous workflow

To observe a real autonomous process, use a clean worktree based on `agentic/autonomous-orchestration-engine`. Do not replay on this branch: the feature is already implemented.

From the repository root in Claude Code with Dynamic Workflow support enabled, invoke:

```text
/autonomous-feature-development Add a device-local product wishlist to the .NET MAUI client. Add a Save/Remove from wishlist action to the product detail view, add a Wishlist tab that lists saved catalog products and an empty state, persist saved catalog item IDs in local app preferences across restarts, and add unit tests for persistence and view-model behavior. Keep the wishlist local to this app installation; do not add backend APIs, database migrations, or account synchronization.
```

The autonomous coordinator invokes specialist authors and independent reviewers, uses bounded retry loops, and stops with BLOCKED if a material decision cannot be derived safely. It does not create human approval records for routine gates.

## Lifecycle and agents

| Phase | Author / executor | Independent gate |
|---|---|---|
| Intake | workflow-operator | Clean-tree/request classification |
| Requirements | requirements-analyst | requirements-reviewer |
| Architecture | solution-architect | architecture-reviewer |
| Planning | planner | plan-reviewer |
| Implementation | dotnet-engineer | — |
| Testing | qa-engineer | Test result artifact |
| Code review | code-reviewer | PASS/FAIL artifact |
| Security review | security-reviewer | PASS/FAIL artifact |
| Final audit | workflow-operator | delivery-auditor |

The Dynamic Workflow coordinator chooses the next agent and owns sequencing/retries. The Python state engine validates transitions and evidence; it is not the agent orchestrator. This is centralized orchestration, not choreography.

## Implementation walkthrough

### Persistence

- `ISettingsService.WishlistItemIdsJson` stores the serialized item-ID list in MAUI Preferences.
- `IWishlistService` exposes the wishlist operations.
- `WishlistService` handles serialization, duplicate prevention, removal, invalid-ID checks, and recovery from invalid local JSON.
- Only product IDs are persisted; current names, prices, brands, and images are loaded from the Catalog service.

### MVVM and navigation

- `CatalogItemViewModel` exposes `IsInWishlist`, a derived button label, and `ToggleWishlistCommand`.
- `WishlistViewModel` loads saved IDs and fetches each saved product by ID through the existing Catalog service, so the wishlist is not constrained by the Catalog list page size.
- `WishlistView` reuses the existing `ProductTemplate` and provides an empty state.
- `AppShell.xaml` adds a Wishlist tab and `MauiProgram` registers the service, view model, and view.

### Tests

The unit tests cover:
- saving IDs and re-creating the service over the same settings;
- duplicate prevention and removal;
- malformed persisted JSON recovery and invalid IDs;
- toggling a product in/out of the wishlist;
- restoring wishlist state when the product detail view is opened;
- showing only saved items and the empty state in the wishlist view model.

## Validation commands

Run the MAUI client unit tests in an environment with the .NET 11 SDK and the required MAUI workload:

```bash
dotnet test tests/ClientApp.UnitTests/ClientApp.UnitTests.csproj
```

Then build/run a supported target, for example Android:

```bash
dotnet build src/ClientApp/ClientApp.csproj -f net11.0-android
```

For manual UI validation:
1. Start the app and open Catalog.
2. Open a product and save it.
3. Switch to Wishlist and confirm the product appears.
4. Remove it from the detail view and return to Wishlist.
5. Restart the app and confirm remaining saved products persist.
6. Confirm the empty state when all products have been removed.

**Execution status for this prepared branch:** test source is committed, but no .NET build or tests were run in this repository-authoring session. Do not treat test presence as a passing result.

## Work-item evidence

See [`.claude/work-items/product-wishlist-reference/`](../../work-items/product-wishlist-reference/). It contains retrospective requirements/design/plan artifacts and NOT_RUN reviewer/audit records. It remains at INTAKE because this was not a live Dynamic Workflow execution.

## What to compare with the supervised branch

The application code and tests should be byte-for-byte identical. The autonomous approach uses the Dynamic Workflow coordinator, separate reviewer agents, and bounded remediation loops. The supervised approach pauses for explicit human approval at requirements, architecture, planning, and final review.
