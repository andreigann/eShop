# Architecture Proposal

> Prepared retrospectively from branch source and test changes. No solution-architect agent or independent architecture-review agent was run.

## Context and current-state findings

- Catalog list routes and handlers are defined in `src/Catalog.API/Apis/CatalogApi.cs`.
- API v1 uses `GetAllItemsV1`, which delegates to the shared query handler with no name/type/brand filters.
- API v2 uses `GetAllItems`, which composes an `IQueryable<CatalogItem>`, applies name/type/brand filters, computes `LongCountAsync`, then includes the brand, orders by name, and applies `Skip`/`Take`.
- `CatalogItem.Price` is a decimal property in `src/Catalog.API/Model/CatalogItem.cs`.
- Functional API tests live in `tests/Catalog.FunctionalTests/CatalogApiTests.cs`. The fixture provisions PostgreSQL using Aspire.

## Proposed design

Extend the v2 list handler with nullable decimal parameters `minPrice` and `maxPrice`. Validate bounds before querying; return typed HTTP 400 Problem Details for negative or inverted bounds. Compose inclusive predicates into the existing query before both total count and page retrieval. Keep ordering and pagination unchanged.

The v1 wrapper calls the shared handler with both bounds unset, isolating new semantics to API v2.

## Contracts and data

- Query parameters: `minPrice`, `maxPrice`.
- Response: existing `PaginatedItems<CatalogItem>`.
- Invalid input: HTTP 400 Problem Details.
- Persistence: no schema or migration change.
- Events: no integration events added or changed.

## Security and privacy

No new identity, authorization, data ownership, or trust boundary is introduced. Numeric input validation is required. Existing API policies remain unchanged.

## Reliability and operations

Filtering is applied before count and pagination, keeping count semantics consistent with returned data. Decimal comparison translation by the existing EF Core provider requires runtime verification. No new infrastructure or background processing is introduced.

## Alternatives considered

- Filtering after materializing the catalog: rejected because it transfers unnecessary rows and complicates count/page semantics.
- Adding a new endpoint: rejected because the v2 list endpoint already supports optional filters.
- Changing v1 and v2 together: rejected because v2 can carry the new behavior without expanding the v1 contract.

## Rollout and rollback

No migration or configuration rollout. Rollback by reverting the handler and tests. Consumers should send the parameters only after deployment.

## Architecture decision

Use optional query parameters and compose predicates into the existing EF Core query. Keep API v1 unchanged. This is a local service/API change, not a new service boundary or system architecture change.

## Assumptions and open questions

The branch source represents the intended feature. Build, provider translation, and end-to-end behavior remain unverified. An independent architecture reviewer has not assessed this proposal.
