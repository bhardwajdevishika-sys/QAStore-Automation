# QAStore test plan

## Objective
Verify the key customer journey of a simulated storefront: authentication, catalog, product discovery, cart, and order creation. Identify functional regressions and produce reproducible pass/fail evidence.

## Scope
| In scope | Out of scope |
| --- | --- |
| Functional, API contract and authorization | Real payment processing |
| Positive, negative, boundary and regression scenarios | Production security audit |
| Responsive viewport and basic keyboard navigation | Cross-browser/device farm and full accessibility conformance |
| Local isolated test data | Load/stress testing and real inventory fulfillment |

## Strategy
1. Start a clean local server and use known product fixture data.
2. Run API cases first; exercise invalid inputs and server-side rules.
3. Run UI cases with a fresh Chromium browser context per test.
4. Capture a screenshot for failures where a page exists.
5. Review failures, file actionable defects, fix, and rerun the regression case.
6. Publish JSON, JUnit and HTML results.

## Entry criteria
Python and Playwright installed, Chromium available for browser tests, local port available, and the demo dataset loaded.

## Exit criteria
All critical API and UI acceptance scenarios executed and passed; no unresolved critical/high functional defects; infrastructure blockers recorded separately.

## Risks
Browser installation may be unavailable on restricted networks. Use API-only mode and rerun blocked UI cases in CI or locally. The practice authentication and checkout are intentionally limited; do not deploy as a real store.

## Manual exploratory charter
- Test empty and long search queries, category/sort combinations.
- Try a product at stock limit, remove it, and add it again.
- Verify keyboard focus when dialogs open and close.
- Try checkout after logout; confirm no order can be submitted with a revoked token.
- Inspect desktop and mobile UI for overflow and readability.
