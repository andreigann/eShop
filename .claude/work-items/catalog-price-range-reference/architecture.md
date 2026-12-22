# Architecture Proposal

> Draft reference artifact reconstructed from the current source tree and feature diff. It is not an architecture-agent result or an approved design.

## Context and current-state findings

- Repository: .NET 11 e-commerce application with services-based architecture and .NET Aspire.
- Affected service: `src/Catalog.API`.
- Route registration is in `src/Catalog.API/Apis/CatalogApi.cs`.
- API versioning maps v1 and v2 item-list handlers separately:
  - v1: `v1.MapGet("/items", GetAllItemsV1)`
  - v2: `v2.MapGet("/items", GetAllItems)`
- The shared v2 list handler builds an `IQueryable<CatalogItem>` and applies name, type, and brand predicates before `LongCountAsync` and page retrieval.
- Catalog item price is a `decimal` property on `CatalogItem`.
- Functional coverage is in `tests/Catalog.FunctionalTests/CatalogApiTests.cs`.

## Proposed design

Extend the existing v2 `GetAllItems` handler with nullable `decimal?` parameters named `minPrice` and `maxPrice`.

1. Validate both supplied bounds are non-negative.
2. Validate that the minimum does not exceed the maximum when both are supplied.
3. Return a typed HTTP 400 `ProblemDetails` result for invalid ranges.
4. Add `Price >= minPrice` and `Price <= maxPrice` predicates to the existing queryable.
5. Keep those predicates before both the total count and the ordered/paged data query.
6. Keep the v1 wrapper calling the shared handler with both price bounds unset, so v2-only query parameters do not change v1 behavior.

No new abstraction is required for two simple scalar predicates.

## Contracts and data

- Request contract (v2): optional query parameters `minPrice` and `maxPrice`, both decimal.
- Response contract: unchanged `PaginatedItems<CatalogItem>`.
- Error contract: HTTP 400 with `ProblemDetails` for negative bounds or an inverted range.
- Persistence: existing Catalog EF Core query against `CatalogItems`; no schema changes or migrations.
- Pagination: `Count` is calculated after all predicates and before `Skip`/`Take`.

## Security and privacy

- No new identity, authorization, trust-boundary, or sensitive-data behavior.
- Query values are typed/bound by ASP.NET Core; predicates use EF Core LINQ parameters.
- No secrets or personal data are introduced.

## Reliability and operations

- Invalid ranges fail fast before database query execution.
- Filter composition remains within the existing query pipeline.
- No new background work, external dependency, configuration, telemetry, or operational component is introduced.

## Alternatives considered

1. **Filter in the existing query (selected):** preserves database-side filtering and correct total-count semantics.
2. Filter the materialized page in memory: rejected because it would produce incorrect paging/count behavior and could require loading unnecessary records.
3. Add a new repository/service: rejected as unnecessary for two predicates in an existing handler.

## Rollout and rollback

- No database migration or configuration rollout is required.
- Rollback is a code revert of the Catalog handler and associated tests.
- API v1 remains unchanged; v2 consumers opt into the new query parameters.

## Architecture decision

Keep the feature within the existing Catalog API v2 list handler. No ADR is warranted for this localized, backward-compatible query extension.

## Assumptions and open questions

- Decimal and currency semantics remain those already used by Catalog.
- Malformed decimal query-string behavior is delegated to the framework binder and is not explicitly tested in this change.
- This design has not passed a separate architecture review in a live workflow.
