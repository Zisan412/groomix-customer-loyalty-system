# Groomix AI Log — MCA Assignment 2

This log uses available Copilot session history, repository files, commits, and
project documentation. It separates user decisions from AI suggestions and
reports.

Dates appear only where session history or Git supports them. Historical test
results are described as reports; they were not rerun for this log. A Git
commit identifies its authoring account, not who wrote each line.

## Project interactions

### 1. Project scope and business-rule planning — 2026-11-24

- **User decided:** Groomix is a fictional personal-care factory selling to
  wholesalers, who then sell to retailers. The user asked to discuss business
  rules before implementation.
- **AI suggested:** A phased React/Django structure and possible approaches
  for cost, wholesale prices, loyalty points, stock, returns, and rewards.
- **Evidence:** The original prompt and AI response are in the local session
  history. These suggestions were not all final decisions; later user
  requirements and the code show what was implemented.

### 2. Frontend demonstration phase — 2026-11-24

- **User decided:** Build the React/Vite interface first, use sample data and
  demo authentication, and do not add backend APIs or real payment processing
  in that phase.
- **AI contributed:** Created the initial two-role workspace screens and
  reported the frontend phase complete.
- **Evidence:** The request and AI response are in session history. Business
  screens still include demo data. No manual browser test is claimed here.

### 3. Django backend phase — 2026-11-25

- **User decided:** Add a modular Django REST backend, use SQLite temporarily
  in that phase, and leave the frontend unchanged.
- **AI contributed:** Created apps for accounts, catalog, orders, payments,
  credit, loyalty, rewards, and returns.
- **Evidence:** The request, AI response, and initial backend commit
  (`984bc33`) are available. The AI response reported passing Django checks
  and 24 passing tests. Raw test output was not available for this review, so
  that result is recorded as an AI report, not an independently verified run.

### 4. PostgreSQL authentication diagnosis — confirmed AI mistake #1 —
2026-11-30

- **User decided:** First inspect PostgreSQL configuration without commands
  or file changes. Later, the user authorized a read-only credential
  comparison and connection attempt.
- **AI mistake:** Before testing a connection, the AI guessed that the
  password was wrong or stale and called the `.env` value hard-coded.
- **How it was detected and corrected:** The user clarified that no
  process-level `DB_PASSWORD` was present and authorized a connection check.
  The check found that Django's password matched the parsed `.env` value.
  PostgreSQL reported `FATAL: database "groomix_db" does not exist`. The AI
  corrected its diagnosis: the database was missing; the connection did not
  fail because of the password.
- **Evidence:** The session history records both the unsupported guess and
  the later diagnostic. No password value is included here.

### 5. Database setup and PostgreSQL test report — 2026-11-30

- **User decided:** Create `groomix_db` only if absent, preserve other
  databases and their data, apply existing migrations, and run Django tests
  against PostgreSQL.
- **AI reported:** The database was created, Django checks and migrations
  succeeded, and all 25 tests passed against PostgreSQL. The AI also reported
  that Django used a separate test database.
- **Evidence:** These instructions and results are in session history. A
  later read-only check confirmed PostgreSQL `groomix_db` was configured and
  the listed migrations were applied. Raw output for the earlier 25-test run
  is not available here, so it remains a historical report, not a fresh run.

### 6. Frontend authentication integration — 2026-11-30

- **User decided:** Connect authentication first, preserve the screens, use
  the backend `ADMIN` or `WHOLESALER` role, and do not connect other business
  modules in that step.
- **AI contributed:** Added a centralized API client and connected login,
  wholesaler registration, current-user lookup, token refresh, logout, and
  role-based route handling.
- **Evidence:** Commit `44a17d3` and the frontend files contain these
  changes. This does not mean the business workspace screens are connected;
  project documentation records those screens as demo-backed.

### 7. Registration API URL configuration — Date not confirmed

- **User decided:** Investigate the registration error without creating a
  user or bypassing backend validation.
- **What was found and changed:** Django registers
  `POST /api/auth/register/`, while the local frontend API base URL lacked
  `/api`. The base URL was corrected.
- **Evidence and uncertainty:** The registration-fix checkpoint records the
  URL mismatch and correction. It does not identify who originally set the
  ignored local `.env` value, so AI authorship of that value is not confirmed.
  No registration request was sent and no account was created.

### 8. Non-JSON HTTP error handling — confirmed AI mistake #2 —
Date not confirmed

- **User decided:** Fix the misleading registration error while preserving
  backend validation messages and not reporting success without backend
  confirmation.
- **AI mistake:** The frontend API client could describe a non-JSON HTTP error
  response as an invalid API response.
- **How it was detected and corrected:** The response parser was reviewed and
  changed so non-JSON error responses retain their HTTP status instead of
  being treated like a malformed successful response. The registration page
  only continues to login after the backend confirms account creation.
- **Evidence:** The registration-fix checkpoint records the parser change.
  It also records a successful frontend build after the fix, but no live
  registration test. The URL issue above is documented separately; the
  available evidence does not establish that the two issues had the same
  cause.

### 9. Factory Admin and security-question recovery — Date not confirmed

- **User decided:** Provision the Factory Admin securely; use security
  questions, not email OTP, for password reset; hash normalized answers;
  require a question and answer during new wholesaler registration; keep
  existing accounts valid.
- **AI contributed:** Added the `create_factory_admin` command, security
  question and reset-challenge handling, signup question handling, tests, and
  migrations.
- **Evidence:** The current models, serializers, views, command, migrations,
  and account tests contain these features. Project history records 38 Django
  tests passing against PostgreSQL and a successful frontend build after the
  signup change. Those are historical results; they were not rerun for this
  log.

### 10. README wording mismatch — 2026-11-30; AI authorship unconfirmed

- **User decided:** Prepare evidence-based assignment documents and keep the
  documentation task separate from application code.
- **What was found and changed:** `backend/README.md` said frontend
  integration was deferred, while the authentication milestone included
  frontend authentication code. The README was updated to distinguish
  integrated authentication from demo-backed business screens.
- **Evidence and uncertainty:** Commit `44a17d3` contains both the
  authentication code and the conflicting README wording. The current README
  change contains the correction. Git identifies the user's account as
  commit author, so it does not prove that AI wrote the original sentence.
  This is a confirmed documentation mismatch, but it is not counted as an AI
  mistake.

## Confirmed AI mistakes

1. **Unsupported PostgreSQL password diagnosis.** The AI guessed at a
   password problem before testing a connection. A later authorized check
   showed the password matched and the database was missing. The AI corrected
   its report.
2. **Non-JSON HTTP error misclassification.** The AI-assisted API client could
   label a non-JSON HTTP error as an invalid API response. The parser was
   changed to preserve the error status. This issue is separate from the
   missing `/api` URL configuration.

## Remaining uncertainty

- The date of the registration URL investigation and parser correction is not
  confirmed in the checkpoint.
- The date of the Factory Admin and security-question implementation is not
  confirmed in the available checkpoint.
- The person who originally set the local API URL is not known.
- Git does not establish who wrote the inaccurate README sentence.
- Raw output for the historical 25-test and 38-test runs is not included in
  the reviewed records. Do not present them as tests run for this log.

