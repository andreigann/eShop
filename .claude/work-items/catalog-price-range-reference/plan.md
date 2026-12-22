# Implementation Plan

> Reference plan reconstructed from the committed diff. No planner/reviewer agent execution or plan gate is recorded.

## Summary

Implement inclusive price-range filtering in the Catalog API v2 list handler while preserving v1 behavior and existing query/pagination semantics.

## Ordered tasks

1. Inspect Catalog route registration, v1/v2 list handlers, CatalogItem.Price, query composition, and functional test fixture.
2. Extend the v2 handler with nullable decimal `minPrice` and `maxPrice`.
3. Validate input: negative bounds and `minPrice > maxPrice` return typed HTTP 400 Problem Details.
4. Add inclusive price predicates to the existing IQueryable before count and page retrieval.
5. Keep the v1 wrapper passing null price bounds.
6. Add tests for inclusive boundaries, independent bounds, name-filter composition, negative bounds, inverted range, and v1 compatibility.
7. Execute focused and repository-wide validation in a .NET 11 environment with a supported container runtime.
   - Record exact commands, exit codes, test counts, and skipped checks; do not infer success from source inspection.

## Validation strategy

- Focused: `dotnet test tests/Catalog.FunctionalTests/Catalog.FunctionalTests.csproj`.
- Broad: `dotnet build eShop.Web.slnf` and `dotnet test --solution eShop.Web.slnf --no-build --no-progress --output detailed`.
- The Catalog fixture starts PostgreSQL through Aspire; Docker or another supported container runtime is required.
- Map each acceptance criterion to an executed test or document why it remains unverified.

## Risks and mitigations

- Handler result-union compile errors: run focused build/test.
- EF Core provider translation differences: execute functional tests against the Aspire PostgreSQL fixture.
- Accidental v1 behavior change: explicit v1 compatibility test.
- Incorrect count or pagination: assert filtered Count and every returned item's price.

## Rollout and rollback

No migration. Revert the handler and tests if compatibility or query behavior regresses.

## Stop conditions

Stop if the feature requires new persistence, currency semantics, pricing rules, or a change to the v1 public contract.
