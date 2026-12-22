# Work Item: Add Catalog API v2 price-range filters

- ID: catalog-price-range-reference
- Workflow: feature-development
- Record type: reference snapshot
- Created: 2026-12-22T07:23:18.061Z
- Initial state: INTAKE
- Source branch: `demo/supervised-catalog-price-range`

## Original request

Add optional inclusive minimum and maximum price filters to the Catalog API v2 item-list endpoint. Support each bound independently; combine price filtering with the existing name, type, and brand filters; reject negative prices and inverted ranges with HTTP 400; preserve API v1 behavior, ordering, count semantics, and pagination; add functional tests.

## Snapshot status

This folder documents the feature already present in this branch. It was assembled after the implementation commit as a reference record. The Claude Code `/feature-development` coordinator, specialist subagents, and Python workflow CLI were not invoked to produce it. No human approval is recorded. The workflow state deliberately remains INTAKE.
