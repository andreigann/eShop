# Implementation Plan

> Reference plan prepared by inspecting the already-committed feature. It is not a plan-agent output or human-approved plan.

## Summary

Extend only the Catalog API v2 item-list query contract and its functional tests. Keep filtering in the existing EF Core query pipeline. No frontend, persistence schema, or infrastructure change is planned.

## Ordered tasks

1. Inspect the v1/v2 list route mappings and shared Catalog query handler.
   - Target: `src/Catalog.API/Apis/CatalogApi.cs`
   - Completion: identify the v1 wrapper and v2 list handler.
2. Add optional nullable decimal query parameters to the v2 handler.
   - Completion: v2 contract exposes `minPrice` and `maxPrice`.
3. Add range validation.
   - Completion: negative values and `minPrice > maxPrice` return HTTP 400 ProblemDetails.
4. Add inclusive price predicates to the existing IQueryable before count and pagination.
   - Completion: count and page are computed from the same filtered query.
5. Preserve v1 behavior by passing null bounds from the v1 wrapper.
   - Completion: existing v1 response behavior is not changed.
6. Add functional tests in `tests/Catalog.FunctionalTests/CatalogApiTests.cs`.
   - Completion: tests cover inclusive boundaries, min-only, max-only, name composition, invalid bounds/range, and v1 compatibility.
7. Run focused and broad .NET validation; record exact output.
   - Completion: actual commands, exit codes, test counts, and skipped checks are captured. This task remains outstanding in this snapshot.

## Validation strategy

Focused command:

```bash
dotnet test tests/Catalog.FunctionalTests/Catalog.FunctionalTests.csproj
```

Broader repository validation:

```bash
dotnet build eShop.Web.slnf
dotnet test --solution eShop.Web.slnf --no-build --no-progress --output detailed
```

The Catalog functional fixture starts PostgreSQL through Aspire; Docker or another supported container runtime is required.

## Risks and mitigations

- Count could be wrong if filtering is applied after pagination; keep filters before count and page operations.
- v1 behavior could regress if new parameters are bound to its old handler; use explicit null delegation.
- Price boundaries could accidentally be exclusive; assert records at both exact boundaries.
- Database translation and API binding require execution in the .NET integration-test environment.

## Rollout and rollback

No migration. Revert the Catalog API handler and functional tests to roll back.

## Stop conditions

Stop if the work requires currency conversion, catalog data-model changes, new authorization rules, or changes to API v1 semantics. Such scope changes require renewed requirements and architecture decisions.
