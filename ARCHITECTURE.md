# Groomix Architecture

## Overview

Groomix is a two-part web application: a Django REST backend and a React
single-page frontend. PostgreSQL is the configured default database. The
backend contains the business APIs for catalog, orders, payments, credit,
loyalty, rewards, and returns. The frontend currently integrates authentication
and security-question account recovery; most workspace screens still use
illustrative in-memory data.

## Technology stack

| Layer | Technology | Role in this repository |
| --- | --- | --- |
| Backend language/framework | Python, Django 5.2 | Application configuration, ORM models, migrations, password handling, and management commands. |
| API | Django REST Framework | JSON serializers, API views/viewsets, validation, permissions, pagination, search, and ordering. |
| Authentication | SimpleJWT and its blacklist app | Bearer access tokens, refresh rotation, logout blacklisting, and reset-time refresh-token invalidation. |
| Database | PostgreSQL by default; optional SQLite configuration | Persistent application data. `psycopg` is the PostgreSQL driver. |
| Configuration | `python-dotenv` | Loads backend `.env` values; process environment values are also supported. |
| Cross-origin requests | `django-cors-headers` | Allows the configured local Vite origins to call the API. |
| Frontend | React 19, JavaScript, Vite 8 | Single-page user interface and local development/production build. |
| Client routing | React Router 7 | Login, registration, password-reset, and role-prefixed workspace routes. |
| Icons | Lucide React | Interface icon components. |

Django/DRF provide server-side validation and role permissions; PostgreSQL
provides relational persistence and constraints. Vite builds the existing
React application. These are descriptions of the technologies actually
configured, not a claim that the system is deployed.

## Backend applications

| Django app | Main responsibility and entities |
| --- | --- |
| `accounts` | Custom `User` with `ADMIN`/`WHOLESALER` roles, registration/login/profile APIs, security-question setup, password-reset challenge flow, and `create_factory_admin` command. |
| `catalog` | `Category` and `Product`; product prices, costs, stock boxes, reserved boxes, and box size. |
| `orders` | `Order` and `OrderItem`; server-priced box orders, state transitions, and order-line snapshots. |
| `payments` | `Payment` records for manual payment/refund submission and Admin verification. No gateway is connected. |
| `credit` | `CreditRequest`, one-to-one `CreditFacility`, and `CreditEntry` ledger. |
| `loyalty` | Singleton-style `LoyaltySettings`, `LoyaltyTransaction`, balance/expiry calculations, checkout redemption, and order-point awarding. |
| `rewards` | `RewardItem` and `Redemption`; separate reward inventory and points-ledger integration. |
| `returns` | `ReturnRequest` and `ReturnItem`; review, inspection, stock restocking, financial adjustments, and point reversals. |

`config/settings.py` installs these apps and configures the custom user model,
JWT authentication, default authenticated API permissions, 20-item pagination,
and search/ordering filters. `config/urls.py` exposes account endpoints and
registers business viewsets with DRF's router.

## Frontend structure and integration boundary

- `src/main.jsx` mounts the React app inside `BrowserRouter`.
- `src/App.jsx` owns authentication/session state, route guards, and shared
  in-memory workspace state.
- `src/api/client.js` is the centralized fetch/JWT client. It uses
  `VITE_API_BASE_URL`, keeps the access token in memory, and optionally keeps a
  refresh token in `sessionStorage`.
- `src/pages/auth/AuthPage.jsx` provides login, wholesaler registration, and
  the security-question password-reset steps.
- `src/layouts/WorkspaceLayout.jsx` provides role-specific navigation.
- `src/pages/DashboardPage.jsx`, `CatalogPage.jsx`, and `WorkspacePage.jsx`
  render the workspaces and business modules.
- `src/data/demoData.js` supplies sample products, orders, payments, returns,
  rewards, wholesalers, and chart figures.
- `src/components/UI.jsx` contains reusable interface elements; styles are in
  `src/styles/global.css`.

The backend role is mapped to the frontend route role (`ADMIN` to `admin`,
`WHOLESALER` to `wholesaler`). The React route guard improves navigation UX;
DRF permissions and queryset scoping are the actual access controls.

### Frontend-to-backend integration map

| Frontend screen/action | Backend endpoint | Current connection |
| --- | --- | --- |
| Sign in | `POST /api/auth/login/` | Integrated; backend returns JWTs and the user role. |
| Wholesaler registration | `POST /api/auth/register/` | Integrated; the backend creates a wholesaler and confirms with a user response, then the UI directs the user to login. |
| Restore current session | `POST /api/auth/refresh/`, then `GET /api/auth/me/` | Integrated. |
| Sign out | `POST /api/auth/logout/` | Integrated; refresh token is blacklisted when the API confirms it. |
| Forgot password | `POST /api/auth/password-reset/question/`, `/verify/`, and `/confirm/` | Integrated security-question flow. |
| Profile/Settings security question | `GET` and `PUT /api/auth/security-question/` | Integrated. The other profile fields remain demo-only. |
| Dashboard/Overview | No matching dashboard-summary API | Sample figures and orders are rendered from frontend demo data. |
| Products / Categories | `GET/POST/PUT/PATCH/DELETE /api/products/` and `/api/categories/` | Backend APIs exist; frontend catalog and category actions are demo-backed. |
| Wholesaler directory | No wholesaler-list endpoint is registered | Frontend shows sample wholesaler rows. |
| Orders / Cart | `/api/orders/` and order action endpoints | Backend APIs exist; frontend cart and order changes are demo-only. |
| Payments & Credit | `/api/payments/`, `/api/credit/requests/`, `/api/credit/me/`, `/api/credit/entries/` | Backend APIs exist; workspace data and actions are demo-only. |
| Loyalty settings / My rewards | `/api/loyalty/settings/`, `/api/loyalty/me/`, `/api/loyalty/transactions/`, `/api/loyalty/adjustments/` | Backend APIs exist; workspace values and changes are demo-only. |
| Rewards Store | `/api/rewards/items/` and `/api/rewards/redemptions/` | Backend APIs exist; frontend store and fulfillment state are demo-only. |
| Returns | `/api/returns/` and its `review`/`inspect` actions | Backend APIs exist; frontend requests and status changes are demo-only. |
| Reports | No report/analytics endpoint is registered | Frontend displays illustrative figures. |

The API client exposes generic request support, but current business screens do
not call it. Do not interpret matching screen labels and API endpoints as an
implemented integration.

**Audit snapshot note:** this integration map reflects the frontend source
inspected before later unreviewed frontend worktree changes appeared. See
`AI_LOG.md`; re-audit those files before relying on this map as a current-state
description.

## Database entities and relationships

The current relational model is represented below. `User` is the custom
`accounts.User` model extending Django's `AbstractUser`.

```mermaid
erDiagram
    USER ||--o{ ORDER : places
    CATEGORY ||--o{ PRODUCT : groups
    PRODUCT ||--o{ ORDER_ITEM : references
    ORDER ||--o{ ORDER_ITEM : contains
    ORDER ||--o{ PAYMENT : has
    USER ||--o{ PAYMENT : submits
    USER ||--o{ CREDIT_REQUEST : requests
    USER ||--o| CREDIT_FACILITY : has
    CREDIT_FACILITY ||--o{ CREDIT_ENTRY : records
    ORDER o|--o{ CREDIT_ENTRY : may_reference
    USER ||--o{ LOYALTY_TRANSACTION : owns
    USER o|--o{ LOYALTY_TRANSACTION : creates
    ORDER o|--o{ LOYALTY_TRANSACTION : relates_to
    REDEMPTION o|--o{ LOYALTY_TRANSACTION : relates_to
    USER ||--o{ REDEMPTION : requests
    REWARD_ITEM ||--o{ REDEMPTION : selected_for
    ORDER ||--o{ RETURN_REQUEST : may_have
    USER ||--o{ RETURN_REQUEST : submits
    RETURN_REQUEST ||--o{ RETURN_ITEM : contains
    ORDER_ITEM ||--o{ RETURN_ITEM : identifies
    USER ||--o{ PASSWORD_RESET_CHALLENGE : receives
```

`LoyaltySettings` is a single-row settings model (the model fixes its primary
key to `1`). Monetary amounts use decimal fields; the current UI/configuration
assumes INR but there is no currency column. Order lines and redemptions retain
historical price/point snapshots. Foreign-key `PROTECT` behavior is used in
several ledger/history relationships to avoid deleting referenced business
records.

## API access and security configuration

- DRF defaults to JWT authentication and authenticated permissions.
- Registration is public but always assigns `WHOLESALER`; role fields are
  read-only in the user serializer.
- `IsFactoryAdmin`, `IsWholesaler`, and combined role permissions protect
  business actions; queryset filters scope wholesaler reads to their own data.
- CORS origins come from `DJANGO_CORS_ALLOWED_ORIGINS`, defaulting to local
  Vite hosts `localhost:5173` and `127.0.0.1:5173`.
- PostgreSQL is the configured default (`groomix_db`, localhost, port 5432,
  role `postgres` unless environment values override it). SQLite is an explicit
  alternate configuration.
- Access tokens are configured for 30 minutes; refresh tokens for one day,
  with rotation and blacklist-after-rotation.
- The frontend environment example contains only the API base URL. Backend
  credentials and Django secrets belong only in the backend environment.

## Migrations and current database observation

The migration files create the app schema and later add security-question/reset
fields, a loyalty audit relation, an order due-date field, and a payment field
alteration. Inspection found no application migration operation that deletes
models or removes fields. During this documentation audit, Django reported all
listed migrations applied to the configured PostgreSQL database
`groomix_db`. This is a read-only observation of the current environment; run
`python manage.py showmigrations` again in the target environment before
submission or deployment.

## Deployment status

No production deployment configuration is present in the inspected repository.
Payment provider integration, frontend business-module integration, background
jobs, and production security hardening are not claimed as available.

