# Groomix Customer Loyalty Rewards System

Groomix is a factory-to-wholesaler customer loyalty system. It contains a
Django REST backend for wholesale catalog, orders, manually verified payments,
credit facilities, loyalty points, rewards, and returns, plus a React frontend.
The authentication screens use the backend; most business workspace pages
currently display illustrative demo data and are not yet connected to those
business APIs.

The implementation notes describe the source snapshot inspected for this
documentation task. Later frontend worktree changes were left untouched and not
reviewed; see [AI_LOG.md](./AI_LOG.md) before treating the frontend status below
as a fresh audit.

## Roles and current capabilities

- **Factory Admin (`ADMIN`)** — manages backend business records and reviews
  workflows. The initial Admin is provisioned with a Django management command.
- **Wholesaler (`WHOLESALER`)** — registers through the public API, signs in,
  and is the buyer role used by the backend.
- Login, wholesaler registration, current-user lookup, token refresh/logout,
  password recovery by security question, and authenticated security-question
  setup are connected to the backend.
- The backend implements product/category APIs, box-based orders, manual
  payment verification, credit, ledger-based loyalty, reward redemptions, and
  return review/inspection.
- The frontend dashboard, catalogue data, orders, payments/credit, loyalty,
  rewards, returns, reports, and most profile fields remain demo-backed.
- Payments are recorded and verified manually. No payment gateway, automatic
  refund transfer, production deployment, or background scheduler is included.

See [ASSUMPTIONS.md](./ASSUMPTIONS.md) for implemented business rules and
unconfirmed assumptions, [ARCHITECTURE.md](./ARCHITECTURE.md) for the actual
stack, data model, and API integration map, and [TEST_PLAN.md](./TEST_PLAN.md)
for existing coverage and the manual checklist. Backend endpoint details are
also documented in [backend/README.md](./backend/README.md).

## Technology

- Backend: Python, Django 5.2, Django REST Framework, SimpleJWT.
- Database: PostgreSQL by default; SQLite can be selected explicitly for local
  work.
- Frontend: React 19, JavaScript, Vite 8, React Router, Lucide React.

## Prerequisites

- Python supported by the Django and dependency versions in
  `backend/requirements.txt` (the repository does not pin a separate Python
  version).
- Node.js compatible with the Vite version in `frontend/package.json`.
- PostgreSQL for the default backend configuration, or choose SQLite explicitly
  for local-only use.

## Setup and run

### Backend

In PowerShell from the repository root:

```powershell
Set-Location .\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Set the backend environment variables in the ignored local `backend/.env`.
`DB_PASSWORD` must contain the local PostgreSQL role password; never put it in
the example file or commit it. The existing
[backend README](./backend/README.md) shows a PowerShell hidden prompt and
documents PostgreSQL/SQLite setup in more detail.

Then run:

```powershell
python manage.py check
python manage.py migrate
python manage.py runserver
```

The API base is `http://127.0.0.1:8000/api/` and Django Admin is
`http://127.0.0.1:8000/admin/`.

Create the first Factory Admin from `backend/` when needed:

```powershell
python manage.py create_factory_admin
```

It prompts for email, first name, last name, and a password entered without
echo. It refuses to create another Admin when one already exists.

### Frontend

Open another PowerShell terminal:

```powershell
Set-Location .\frontend
npm install
Copy-Item .env.example .env
npm run dev
```

`frontend/.env.example` sets `VITE_API_BASE_URL` to the local API base. Update
that URL only when the backend is hosted elsewhere. Do not put backend
credentials, Django secret keys, access tokens, or refresh tokens in frontend
environment variables.

The production bundle can be built with:

```powershell
npm run build
```

## Environment files and secrets

The repository includes separate examples:

- `backend/.env.example` — Django settings and PostgreSQL connection
  placeholders; `DB_PASSWORD` is empty and the Django secret is explicitly a
  replacement placeholder.
- `frontend/.env.example` — API URL only.

Local `.env` files are ignored by Git. Keep real secrets in those local files
or a deployment secret manager; never copy them into documentation or commit
them.

## Tests and verification

Backend tests are run from `backend/`:

```powershell
python manage.py test
```

The existing backend suite contains 38 test methods. Project history records a
full run with all 38 passing against PostgreSQL; see [TEST_PLAN.md](./TEST_PLAN.md)
for the scope, prior-result caveat, current migration observation, and manual
checks. The frontend package currently has no test script or frontend test
suite.

## Deployment status

This repository does not include production deployment configuration. Do not
consider the demo-backed business screens, payment recording, or local setup
instructions a deployed production service.

