# Defect report: QA-001

**Title:** Session token remains valid after sign-out  
**Severity:** High in the sandbox's authentication scope  
**Priority:** High  
**Status:** Fixed in source; API regression verified. UI verification requires a browser.  
**Environment:** QAStore local API, Python 3.12

## Steps to reproduce (pre-fix)
1. Sign in to obtain a session token.
2. Sign out in the storefront (original client only cleared its local token).
3. Use the previously returned token for a simulated checkout request.

**Expected:** Signing out invalidates the session on the server; checkout with the revoked token returns HTTP 401.

**Actual (pre-fix):** No server logout endpoint existed, so the server retained the token. The regression test failed on the expected logout HTTP 200 response: `404 != 200`.

## Root cause
Logout only updated client-side state. Server sessions were not revoked.

## Resolution
Added authenticated `POST /api/logout` and updated client sign-out to call it before clearing local state. Added API-11 to verify that the revoked token cannot place an order.

## Retest evidence
- Before fix: API-11 failed with `AssertionError: 404 != 200`.
- After fix: check API-11 in the included `reports/index.html`.
- UI-01 also exercises sign in/sign out; its actual execution state is in the report.
