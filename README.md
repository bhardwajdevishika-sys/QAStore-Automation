# QAStore Automation

**[Live demo](https://bhardwajdevishika-sys.github.io/QAStore-Automation/)** · [Initial test execution dashboard](https://bhardwajdevishika-sys.github.io/QAStore-Automation/test-report.html) · [CI runs](https://github.com/bhardwajdevishika-sys/QAStore-Automation/actions)

The GitHub Pages demo uses an in-browser mock API for login, cart and checkout. It does not deploy the Python backend or transmit customer data. Run the original app locally to test the real REST API.

A self-contained QA engineering portfolio project built around a simulated e-commerce storefront. It combines API testing, end-to-end browser automation, regression testing, manual QA documentation and CI reporting.

> **Practice environment:** All products, credentials and orders are fictional. No real payments or customer data. The login system is a teaching stub, not production authentication.

## What it demonstrates

- **Python + unittest:** readable, isolated test cases with assertions.
- **Playwright:** browser automation for login, search/filter, shopping cart, checkout, mobile layout and keyboard basics.
- **REST API testing:** status codes, payloads, negative paths, boundary values, authorization and server-side totals.
- **Regression testing:** documented session-revocation defect, failing test before fix, passing test after fix.
- **GitHub Actions:** runs the suite on pushes and pull requests; publishes HTML, JSON and JUnit reports.

## Quick start

Requires Python 3.12+ (other versions may work), internet access for initial dependency installation, and Chromium.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python -m playwright install chromium
python run_tests.py
```

On Linux, if browser system dependencies are missing, use `python -m playwright install --with-deps chromium`. Set `CHROMIUM_PATH` only if you want to use an existing compatible browser.

To run API tests without a browser:

```bash
python run_tests.py --suite api
```

The runner starts the application on a free localhost port and generates results in `reports/`. Open `reports/index.html` in your browser. The runner exits nonzero on any failures or infrastructure errors. Unexecuted cases are marked **BLOCKED**, not passed.

### Explore the demo app

```bash
python app/server.py
```

Open http://127.0.0.1:8000. Use test account `tester@example.com` / `TestPass123!`. The site is only a simulated store; checkout requires no card details.

## Test coverage

| Area | Automated scenarios |
| --- | ---: |
| API (incl. auth, inventory, totals, validation) | 11 |
| UI (incl. login, filters, cart, checkout, mobile, keyboard) | 12 |
| Total defined | 23 |

Coverage is scenario-based, not a measured percentage of source code. Browser cases require Chromium. The included report records the **actual** execution result and distinguishes blocked tests. GitHub Actions is configured to install a supported browser and run everything.

## Repository structure

```
app/
  server.py         # Local API and static web server
  web/              # Original responsive store
tests/
  test_api.py       # API and regression tests
  test_ui.py        # Playwright end-to-end tests
docs/
  test-plan.md
  test-cases.csv
  bug-report.md
reports/
  index.html        # Actual execution dashboard
  results.json
  junit.xml
.github/workflows/qa.yml
run_tests.py
requirements.txt
```

## Limitations

- The included app is a sandbox, not a production store. No database, real inventory updates, payment integration or hardened security.
- Browser checks cover basic keyboard interaction and one mobile viewport; they are not a full accessibility or device audit.
- The browser runtime was unavailable in the authoring workspace; see the generated report and rerun the browser suite locally or in CI.
- No claim of full production readiness or code-coverage measurement is made.

## Portfolio presentation

**Project title:** QAStore — E-commerce QA Automation  
**Resume description:** Built an end-to-end QA automation framework for a simulated e-commerce application using Python, Playwright and REST API testing; designed positive, negative and boundary-value cases, added regression coverage, and implemented automated HTML/JUnit reporting and GitHub Actions CI configuration.
