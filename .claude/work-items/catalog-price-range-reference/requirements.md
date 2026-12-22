# Requirements Specification

> Draft reference artifact prepared from the feature request and committed code. It was not authored or approved during a live Claude Code workflow run.

## Problem statement

The Catalog API v2 item-list endpoint supports filtering by item name, catalog type, and brand, but it does not expose a price range. Consumers need to retrieve catalog items within a selected price interval without downloading the full catalog and filtering client-side.

## Scope

### In scope

- Add optional `minPrice` and `maxPrice` query parameters to the API v2 `GET /api/catalog/items` endpoint.
- Apply inclusive lower and upper price bounds.
- Allow either bound to be supplied independently.
- Combine price predicates with existing name, type, and brand predicates.
- Reject negative bounds and inverted ranges with HTTP 400.
- Preserve result shape, ordering, total count semantics, and pagination.
- Preserve the existing v1 list endpoint behavior.

### Out of scope

- Changes to API v1 contract or behavior.
- Catalog database schema changes or migrations.
- New services, repositories, or integration events.
- Frontend or client application changes.
- Currency conversion, tax calculations, or localized price formatting.
- Changes to catalog item creation or update behavior.

## Actors and user journeys

- A catalog API consumer requests items in a price range.
- A consumer requests only a minimum price or only a maximum price.
- A consumer combines price constraints with the existing name/type/brand filters.
- A v1 consumer continues using the existing endpoint without price-filter semantics.

## Functional requirements

1. API v2 accepts optional decimal query parameters `minPrice` and `maxPrice`.
2. When supplied, `minPrice` includes items whose price is equal to or greater than the bound.
3. When supplied, `maxPrice` includes items whose price is equal to or less than the bound.
4. Either parameter may be omitted.
5. The price predicates are combined with existing filters using the endpoint's current intersection semantics.
6. Negative minimum or maximum values are rejected with HTTP 400.
7. A request where `minPrice` is greater than `maxPrice` is rejected with HTTP 400.
8. The paginated response `Count` represents the total number of items matching all active filters before pagination.
9. Existing name ordering and page-index/page-size behavior are preserved.
10. API v1 continues to return its previous unfiltered-by-price behavior, even if a caller includes query parameters introduced only for v2.

## Non-functional requirements

- Filtering must remain in the database query; do not materialize the full catalog and filter in memory.
- Keep the change local to the existing Catalog API handler.
- Do not introduce schema, configuration, or infrastructure changes.
- Use the existing typed minimal-API response conventions and test fixture.

## Acceptance criteria

- AC1: v2 returns items priced exactly at the minimum boundary.
- AC2: v2 returns items priced exactly at the maximum boundary.
- AC3: v2 excludes items below the minimum and above the maximum.
- AC4: minimum-only and maximum-only requests work independently.
- AC5: price and name filters can be combined.
- AC6: negative minimum and maximum values return HTTP 400.
- AC7: an inverted range returns HTTP 400.
- AC8: returned `Count` reflects the filtered result set, not just the current page.
- AC9: v1 behavior remains unchanged.
- AC10: the existing response shape, ordering, and pagination remain unchanged.

## Edge cases and error behavior

- No price bounds: existing v2 list behavior.
- Minimum only: all items with price greater than or equal to the minimum.
- Maximum only: all items with price less than or equal to the maximum.
- Equal bounds: items with exactly that price.
- Negative bound: HTTP 400.
- Minimum greater than maximum: HTTP 400.
- No matches: successful response with an empty data collection and count zero.
- Malformed decimal input: retain ASP.NET Core query-binding behavior (normally a client error); confirm with an integration test if this is added to the explicit contract.

## Dependencies and assumptions

- Catalog item price is represented as .NET `decimal`.
- API versioning and minimal endpoint mapping remain as currently configured.
- The Catalog functional-test fixture supplies seeded PostgreSQL data through Aspire.
- Price values use the application's existing currency/decimal semantics; this feature does not introduce currency conversion.

## Open questions and risks

- Decimal scale and currency semantics are inherited from the current Catalog API and are not changed here.
- The behavior of malformed decimal strings is not explicitly asserted by the added tests.
- Test execution and independent code/security reviews remain outstanding in this reference snapshot.
