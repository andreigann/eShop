# Implementation Plan

> Reference plan reconstructed from the committed source diff. It was not approved through the supervised workflow.

## Summary

Implement a device-local product wishlist in the MAUI client using existing MVVM, Shell navigation, Catalog service, and Preferences-backed settings.

## Ordered tasks

1. Extend `ISettingsService` and its implementation/mock with a JSON preference for saved catalog item IDs.
2. Add `IWishlistService` and `WishlistService` with unique add/remove/contains/read operations and malformed-data recovery.
3. Inject the wishlist service into `CatalogItemViewModel`; restore state on navigation and add a toggle command.
4. Add a save/remove button to `CatalogItemView.xaml`.
5. Add `WishlistViewModel` to read saved IDs and fetch each saved product by ID with `GetCatalogItemAsync` (parallelized with `Task.WhenAll`) rather than filtering a paged catalog-list response.
6. Add `WishlistView.xaml` and code-behind, reusing `ProductTemplate` and existing navigation.
7. Add a Wishlist Shell tab and register the new service, view model, and view in `MauiProgram`.
8. Add unit tests for service persistence, duplicate/removal/error handling, detail toggle/state restoration, and WishlistViewModel filtering/empty state.
9. Build and execute the MAUI unit tests and at least one supported platform target; record exact commands and results.

## Validation strategy

- Unit tests: `dotnet test tests/ClientApp.UnitTests/ClientApp.UnitTests.csproj`.
- Build a supported target, for example `dotnet build src/ClientApp/ClientApp.csproj -f net11.0-android`, with .NET 11 and the Android workload installed.
- Manual UI: add a product, view Wishlist, remove it, switch tabs, restart the app, and verify persistence.
- Confirm no backend projects or database migrations changed.

## Risks

- The MAUI XAML compiler may detect binding or resource issues not visible by source inspection.
- Preferences are device-local and not user-scoped.
- Fetching each saved product individually creates one Catalog request per saved ID; use a batch lookup if wishlist usage grows.
- Platform-specific Shell behavior should be checked on at least one supported device/emulator.

## Stop conditions

Stop and seek product/security approval if the wishlist must be private to an account, synchronized across devices, or backed by server-side state.
