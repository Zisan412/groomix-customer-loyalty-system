# Groomix Test Plan

## Status definitions

- **Passed** — supported by a recorded automated run or a command executed
  during this documentation audit.
- **Pending** — should be exercised manually; no manual result is recorded.
- **Not Implemented** — the corresponding testable capability or test suite
  does not exist in the current repository.

This documentation-only task did not run the Django test suite or frontend
build. The earlier project history records a complete Django run with 38 tests
passing against PostgreSQL and a successful frontend production build. Treat
those as previous results, not fresh results from this task.

## Existing automated tests

The backend has eight app-level `tests.py` modules with 38 test methods in
total. Tests use Django REST Framework's `APITestCase` and isolated test
records.

| App / test module | Methods | Existing coverage | Recorded status |
| --- | ---: | --- | --- |
| `accounts/tests.py` | 16 | Wholesaler-only registration, required security question/answer, duplicate email, login/profile, bad credentials, Factory Admin management command, role access, unauthenticated profile, hashed answers, reset challenge/answer/attempt limit, token invalidation, accounts without a question, refresh and logout. | Passed in prior full-suite run (38 tests against PostgreSQL). |
| `catalog/tests.py` | 3 | Active product visibility and box-size data; wholesaler cannot manage catalog; Admin can update product. | Passed in prior full-suite run. |
| `credit/tests.py` | 2 | Credit request approval creates a facility; wholesaler sees only own requests. | Passed in prior full-suite run. |
| `loyalty/tests.py` | 2 | Expiry does not consume newer point lots; Admin adjustments are audited and role-restricted. | Passed in prior full-suite run. |
| `orders/tests.py` | 8 | Server-side prices and snapshots, cancellation/reservation behavior, checkout points, stock reservation, ownership filtering, credit approval/payment flow, loyalty award timing, and status restrictions. | Passed in prior full-suite run. |
| `payments/tests.py` | 3 | Pending submissions do not change paid amount; pending amounts cannot exceed remaining balance; Admin verification updates order payment state. | Passed in prior full-suite run. |
| `returns/tests.py` | 2 | Seven-day window and a partial-return flow including restock, refund record, and points reversal. | Passed in prior full-suite run. |
| `rewards/tests.py` | 2 | Rejection restores reserved stock and points; insufficient points block redemption. | Passed in prior full-suite run. |
| **Total** | **38** | Backend API/business-rule coverage described above. | **Passed in prior full-suite run against PostgreSQL.** |

The current repository has no frontend test files or `test` script in
`frontend/package.json`; frontend automated tests are **Not Implemented**.

## Current database and migration checks

| Check | Result |
| --- | --- |
| `python manage.py showmigrations` | Passed during this audit; all listed application and Django migrations were marked applied. |
| Configured database engine/name | Passed during this audit; Django reported `postgresql groomix_db`. |
| Fresh test execution in this documentation task | Not run, to keep the task documentation-only. |

## Manual end-to-end checklist

These are execution steps, not claims that the flows have been manually tested.
Use a development/test database, not the existing data-bearing database, for
any workflow that creates accounts or business records.

| Manual scenario | Expected result | Status |
| --- | --- | --- |
| Start the backend and frontend using the setup instructions in `README.md`. | Vite reaches Django at the configured API URL; CORS permits the local origin. | Pending |
| Provision the first Factory Admin with `python manage.py create_factory_admin`. | Password entry is hidden; the new user has the backend `ADMIN` role; the command refuses a duplicate Admin. | Pending manual check; command behavior has automated coverage. |
| Sign in as Factory Admin through the existing login screen. | Backend confirms credentials; the app routes according to the returned `ADMIN` role. | Pending |
| Register a wholesaler with a security question and answer. | Backend returns account creation confirmation; role is `WHOLESALER`; user is directed to login. | Pending |
| Attempt a duplicate email and invalid registration values. | Backend validation is shown; the UI does not report success. | Pending manual check; duplicate and required fields have automated coverage. |
| Sign in as the registered wholesaler. | Backend returns the `WHOLESALER` role and the app opens the wholesaler workspace. | Pending |
| Attempt to open the other role's route or call an Admin-only API as a wholesaler. | UI redirects and backend returns an authorization error for protected operations. | Pending manual check; API role tests exist. |
| Complete password recovery with the correct security answer. | The matching saved question is displayed, a new password is accepted, and the user can log in with it. | Pending manual check; API flow is covered in backend tests. |
| Complete password recovery with a wrong answer or an account without a question. | Reset is denied; the frontend displays the backend response without exposing stored hashes. | Pending manual check; wrong answer and no-question cases are covered by backend tests. |
| Use the Profile/Settings security-question setup for an older account. | Question and answer are saved; answer is hashed; reset flow can use it later. | Pending |
| Refresh and then log out. | Refresh token rotates; logout blacklists it; the old token cannot refresh. | Pending manual check; API behavior has automated coverage. |
| Place an order, submit/verify payment, approve credit, award points, redeem a reward, and process a return using API-backed UI screens. | All business records and balances are reflected from the server. | Not Implemented in the frontend: those workspace screens still use demo data. Backend APIs exist and have focused automated coverage. |
| Complete a real card/UPI payment or automatic refund. | Provider executes and confirms settlement/refund. | Not Implemented: no provider is connected. |

## Coverage gaps and recommendations

- Add frontend tests when a test runner and UI testing dependencies are adopted;
  cover auth response handling, role routing, and the security-question reset
  flow.
- Prior to connecting business screens, add end-to-end tests that exercise the
  browser against an isolated backend/database, rather than treating demo
  interactions as successful API behavior.
- Add tests for API behavior that is currently not covered, including
  registration/login throttling, invalidated sessions, administrative queryset
  visibility across every endpoint, and the observable password-reset response
  differences noted in `ASSUMPTIONS.md`.
- Re-run the full backend suite against PostgreSQL and `npm run build` in the
  submission environment; record fresh output and date before marking those
  checks as currently Passed.

