# Requirements Specification

> Prepared retrospectively from the existing demo implementation. Not produced or validated by a requirements-agent workflow execution.

## Problem statement

Catalog API v2 clients can filter the catalog by item name, type, and brand, but cannot constrain the result set by price. Add optional price bounds so clients can request a price interval without changing the existing list response contract.

## Scope

### In scope

- Add nullable decimal query parameters `minPrice` and `maxPrice` to the v2 `GET /api/catalog/items` endpoint.
- Apply `minPrice` inclusively (`Price >= minPrice`) and `maxPrice` inclusively (`Price <= maxPrice`).
- Allow either bound to be omitted.
- Combine price predicates with the existing `name`, `type`, and `brand` filters.
- Reject negative bounds and `minPrice > maxPrice` with HTTP 400.
- Preserve the existing paginated response and ordering.
- Preserve the v1 list endpoint behavior.
- Add functional tests for boundaries, independent bounds, composition, invalid values, and v1 compatibility.

### Out of scope

- Database schema changes or migrations.
- New pricing services, domain entities, or events.
- Changes to Catalog API v1 filtering semantics.
- UI/client changes.
- Currency conversion, tax, discounts, or localization behavior.
- Changes to existing pagination limits or ordering.

## Actors and user journeys

- A catalog API client requests items within a minimum and/or maximum price.
- A client combines a price range with existing name, type, or brand filters.
- A client sends an invalid range and receives a client error rather than an silently empty result.

## Functional requirements

1. The endpoint accepts optional decimal `minPrice` and `maxPrice` query parameters.
2. Either bound may be used without the other.
3. Both bounds are inclusive.
4. Price filters compose with the existing name, type, and brand filters using the existing intersection semantics across filter categories.
5. A negative bound returns HTTP 400.
6. When both bounds are supplied and the minimum exceeds the maximum, the endpoint returns HTTP 400.
7. The result count reflects all active filters before pagination.
8. The returned page retains the existing name ordering and page-index/page-size semantics.
9. API v1 list behavior remains unchanged; the v2-only parameters do not filter v1 results.

## Non-functional requirements

- Filtering remains in the database query; do not materialize the full catalog before filtering.
- No additional database round trip is introduced solely for price filtering.
- Preserve the existing JSON response shape and API versioning conventions.
- Keep the change local to the Catalog API and its functional tests.

## Acceptance criteria

- A v2 request with both bounds returns only items whose prices are within the inclusive interval.
- An item exactly at either boundary is included.
- A v2 request with only `minPrice` returns no item below that bound.
- A v2 request with only `maxPrice` returns no item above that bound.
- Price filtering composes correctly with a name filter.
- Negative minimum and maximum values return HTTP 400.
- A minimum greater than the maximum returns HTTP 400.
- `Count`, `PageIndex`, and `PageSize` describe the filtered result set.
- A v1 request containing a v2-only price parameter retains v1 behavior.
- Existing Catalog functional tests continue to pass.

## Edge cases and error behavior

- No price bounds: existing v2 list behavior.
- Minimum only or maximum only: apply the one supplied predicate.
- Zero is a valid bound.
- Negative bound: HTTP 400.
- Inverted range: HTTP 400.
- Equal bounds: match items at exactly that price.
- No matching items: successful empty paginated result.

## Dependencies and assumptions

- The Catalog API's existing EF Core provider can translate decimal comparisons.
- Existing query parameters and API versioning remain authoritative.
- The seeded Catalog fixture includes products at the chosen boundary values used by the functional tests.

## Open questions and risks

- None identified for the bounded API-only scope. Runtime validation remains outstanding.
