# Work Item: Add Catalog API v2 price-range filters

- ID: catalog-price-range-reference
- Workflow: autonomous-feature-development
- Record type: reference snapshot
- Created: 2026-12-22T07:24:32Z
- Initial state: INTAKE
- Execution status: NOT_EXECUTED

## Request origin

This example feature was selected during the conversation in response to the request to implement one simple, identical feature in both agentic approaches. The specific feature scope was selected as a small, low-risk Catalog API change.

## Feature request

Add optional, inclusive `minPrice` and `maxPrice` query parameters to the Catalog API v2 item-list endpoint. Support each bound independently; combine price filters with existing name, type, and brand filters; reject negative values and an inverted range with HTTP 400; preserve v1 behavior, sorting, response shape, count, and pagination; add functional tests.

## Record qualification

The application implementation and tests were committed before this reference snapshot was created. This folder documents the existing change retrospectively. Claude Code's native Dynamic Workflow and specialist agents were not executed. The artifacts below are reference documentation, not subagent results, gate results, or evidence of successful orchestration.
