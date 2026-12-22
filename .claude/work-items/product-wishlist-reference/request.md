# Work Item: Add a device-local product wishlist to the MAUI client

- ID: product-wishlist-reference
- Workflow: autonomous-feature-development
- Record type: retrospective reference snapshot
- Created: 2026-12-22
- State: INTAKE
- Execution status: NOT_EXECUTED_IN_CLAUDE_CODE

## Feature request

Add a device-local product wishlist to the .NET MAUI client. Customers can save/remove catalog products from the product detail view and open a Wishlist tab to view saved products. Persist catalog item IDs in local app preferences across app restarts. Add unit tests for persistence, duplicate handling, removal, and view-model behavior.

## Explicit scope boundary

This demo is local to one app installation. It is not account-scoped, not synchronized across devices, and not backed by a server-side wishlist API. Anyone using the same installation can see the saved list.

## Record qualification

The application implementation and unit-test source were committed before this reference snapshot was created. Claude Code's native Dynamic Workflow runtime, specialist authors/reviewers, Python workflow CLI, and test commands were not executed. This folder documents the existing diff retrospectively; it is not evidence that any autonomous gate passed.
