# Architecture Proposal

> Retrospective reference artifact derived from the committed MAUI client diff. No architect agent or human architecture approval was involved.

## Current state

- The MAUI client uses Shell tabs in `src/ClientApp/AppShell.xaml`.
- Product selection navigates to `CatalogItemView` and passes a `CatalogItem` route parameter.
- `CatalogItemViewModel` owns the product detail actions.
- `ISettingsService` abstracts MAUI Preferences-backed settings.
- Catalog data is exposed through `IAppEnvironmentService.CatalogService`.
- Views use the shared `ContentPageBase`, view models derive from `ViewModelBase`, and product tiles reuse `ProductTemplate`.

## Proposed design

Introduce `IWishlistService` and `WishlistService` under `Services/Wishlist`.

- Persist a JSON array of integer catalog IDs through `ISettingsService.WishlistItemIdsJson`.
- Use a set while reading/updating to guarantee uniqueness.
- Return sorted IDs for deterministic behavior.
- Validate IDs before add/remove.
- Treat malformed persisted JSON as empty and reset the preference.

Extend `CatalogItemViewModel` with `IsInWishlist`, a derived button label, and `ToggleWishlistCommand`. Resolve the initial state from the service when the route parameter is applied.

Add `WishlistViewModel` and `WishlistView`. The view model reads the saved ID set and fetches each saved product by ID through the existing `GetCatalogItemAsync` method rather than filtering the paged catalog list. This keeps saved products available even when they are outside the first catalog page. The page reuses the existing `ProductTemplate`, uses the existing product-detail route, and displays an empty view when the resulting list is empty.

Add a Shell tab and register the service, view model, and view in `MauiProgram`.

## Data and persistence

- Persisted preference key: `wishlist_item_ids`.
- Persisted value: JSON array of catalog item IDs, for example `[12,34]`.
- No product names, images, prices, or customer data are persisted.
- Local MAUI Preferences are device/app-installation scoped, not account-scoped.
- No backend API, database table, or migration is introduced.

## Alternatives considered

- Persist full product DTOs: rejected because the Catalog API is the source of truth for mutable product information.
- Add backend/account wishlist: rejected for this small demo because it would require API, persistence, authorization, and migration changes.
- Add wishlist action to every product tile: deferred; product detail is the single clear toggle point and avoids introducing commands into the shared tile template.

## Security and privacy

No secrets or sensitive customer data are stored. The saved IDs are local to the app installation. They are shared by users of that installation; do not represent this as a private account wishlist. If account-level privacy is required, move storage server-side and scope it to the authenticated subject.

## Reliability and operations

Malformed stored JSON must not prevent the app from opening; the service resets it to an empty list. Missing Catalog results are omitted from the visible list. Wishlist state is refreshed whenever the Wishlist page appears. The current implementation makes one Catalog item request per saved ID; a future high-volume/account-backed wishlist should use a batch lookup and server-side user scoping.

## Rollout and rollback

No migration or backend rollout. Revert the MAUI page, view model, service, preferences property, registration, and tests to roll back.
