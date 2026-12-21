# Architecture Rules

- eShop is a .NET 11 services-based application orchestrated with .NET Aspire. Confirm the affected service boundary in code before designing a change.
- Preserve established service ownership, API/event contracts, dependency direction, and Aspire resource configuration.
- Do not assume a monolith, Clean Architecture, vertical slices, Angular, SQL Server, or a particular ORM. Derive architecture from repository evidence.
- Keep service-specific business logic with its owning service. Avoid cross-service database access and hidden coupling.
- Treat API, event, and persisted-data changes as compatibility decisions. Document migration and rollout implications.
- Prefer existing platform capabilities and central package management. Justify new dependencies.
- For material architectural decisions, create an ADR under .claude/decisions/ using the provided template after approval.
