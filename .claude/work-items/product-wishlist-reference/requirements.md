# Requirements Specification

> Retrospective reference artifact based on the committed demo implementation. Not produced or approved by a requirements-agent workflow execution.

## Problem statement

Customers using the eShop MAUI client have no way to keep a short list of products they want to revisit. Add a simple wishlist that is visible in the client and persists between app launches.

## Scope

### In scope

- Add a save/remove action to the Catalog product detail view.
- Show a clear saved/not-saved state and update the action label.
- Add a Wishlist tab to the main Shell tab bar.
- Display current catalog details for saved products by using the existing Catalog service.
- Show an empty state when no products are saved.
- Persist the saved catalog item IDs in local MAUI Preferences.
- Handle duplicate additions and removals safely.
- Recover from malformed local preference JSON by treating the wishlist as empty.
- Add unit tests for the service and view models.

### Out of scope

- Backend API or database changes.
- Account-scoped wishlist behavior or cross-device synchronization.
- Sharing wishlists between users.
- Wishlist quantities, pricing notifications, stock alerts, or recommendations.
- Add-to-cart behavior changes.
- Web storefront or other client changes.

## User journey

1. Customer opens Catalog and selects a product.
2. Customer taps Save to wishlist.
3. The detail action changes to Remove from wishlist.
4. Customer opens the Wishlist tab and sees saved catalog products.
5. Customer opens a saved product and removes it.
6. The Wishlist tab refreshes when it becomes visible.
7. Saved IDs remain available after the app restarts.

## Functional requirements

1. Each catalog item can be added to the wishlist.
2. Adding an already-saved item does not create duplicates.
3. An item can be removed from the wishlist.
4. Product detail displays the current saved state when opened.
5. The Wishlist tab lists only currently saved products returned by the Catalog service.
6. The Wishlist tab shows an empty state when no saved items are available.
7. Saved item IDs persist using the existing MAUI Preferences-backed settings implementation.
8. Invalid or malformed persisted JSON is recovered as an empty wishlist rather than crashing the page.
9. Non-positive catalog IDs cannot be added or removed.
10. The existing Catalog, Basket, Orders, and Map navigation behavior is not changed.

## Non-functional requirements

- Keep the implementation in the existing MAUI MVVM conventions.
- Reuse the current Catalog service, product model, product template, and Shell navigation.
- Do not persist stale product payloads such as price, name, or image URL; persist only item IDs.
- Do not add a backend dependency, migration, or new external package.
- Keep service behavior deterministic and unit-testable through the existing settings abstraction.

## Acceptance criteria

- A product can be saved from its detail view.
- The detail button changes from SAVE TO WISHLIST to REMOVE FROM WISHLIST after saving.
- Reopening the same product restores the saved state.
- Saved products appear in the Wishlist tab.
- Removing a product from its detail view removes it from the wishlist list when the tab is revisited.
- Saved IDs survive recreation of the WishlistService over the same settings store.
- Duplicate additions produce one ID.
- Invalid persisted JSON results in an empty wishlist and resets the stored value to an empty JSON array.
- The unit tests pass on a supported .NET 11/MAUI test environment.
- Existing app navigation and basket behavior remain unchanged.

## Edge cases

- Empty wishlist: show an empty-state message.
- Duplicate add: no-op.
- Remove missing ID: no-op.
- Non-positive ID: reject with ArgumentOutOfRangeException.
- Invalid JSON in local preferences: recover to empty list.
- A saved ID not returned by Catalog service: it is not displayed; stored ID is retained until explicitly removed or preference data is reset.
- App reinstall/cleared app data: local wishlist is lost; it is not server-backed.

## Assumptions and risks

The local-only behavior is a deliberate demo choice. It is not a suitable substitute for an account wishlist where users expect synchronization or private per-user state.
