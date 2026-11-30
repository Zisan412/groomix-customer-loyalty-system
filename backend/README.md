# Groomix Backend

Backend APIs for the Groomix customer loyalty system. This project uses Django
5.2, Django REST Framework, JWT authentication, and PostgreSQL. SQLite remains
available as an explicit local-only option. The React frontend currently
integrates authentication and security-question account recovery; business
workspace screens remain demo-backed and are not connected to the business APIs.

## PostgreSQL 18.6 setup (Windows)

PostgreSQL can host several independent databases on the same server and port.
For example, `groomix_db`, `inventory_db`, and `another_project_db` are separate
databases and can belong to different projects.

Check the installed service and client:

```powershell
Get-Service postgresql-x64-18
psql --version
```

Connect as the existing PostgreSQL administrator. `-W` asks for the password
using PostgreSQL's hidden terminal prompt:

```powershell
psql -U postgres -d postgres -W
```

At the `postgres=#` prompt, inspect the server, role, and databases:

```sql
SELECT version();
SELECT current_user;
\l
```

If `groomix_db` does not appear in `\l`, create it (do not drop or recreate an
existing database):

```sql
CREATE DATABASE groomix_db;
```

Check that the current role can connect and create objects in the target:

```sql
SELECT has_database_privilege(current_user, 'groomix_db', 'CONNECT') AS can_connect,
       has_database_privilege(current_user, 'groomix_db', 'CREATE') AS can_create_objects;
\q
```

The configured role is the existing `postgres` administrator; this setup does
not create users or change passwords. If database creation or permissions are
denied, stop and resolve access with the database administrator rather than
changing roles or passwords.

## Install and run (Windows PowerShell)

From the repository root:

```powershell
Set-Location .\backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
$securePassword = Read-Host "PostgreSQL password for postgres" -AsSecureString
$credential = New-Object System.Management.Automation.PSCredential('postgres', $securePassword)
$env:DB_PASSWORD = $credential.GetNetworkCredential().Password
python manage.py check
python manage.py migrate
python manage.py create_factory_admin
python manage.py runserver
```

The password is entered without echo and kept in the current PowerShell
process's environment for these commands; it is not saved by this procedure.
Repeat the secure prompt in a new terminal session. Alternatively, you may set
`DB_PASSWORD` in the ignored local `.env` file. Never put a real password in
`.env.example` or commit `.env`.

The API is available at `http://127.0.0.1:8000/api/` and Django Admin at
`http://127.0.0.1:8000/admin/`. Use `Ctrl+C` to stop the server. If PowerShell
blocks virtual-environment activation, use the Python executable directly:
`.venv\Scripts\python.exe manage.py runserver` in the same terminal session
after setting `DB_PASSWORD`.

`backend/.env.example` contains PostgreSQL placeholders. Django reads
`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT` from the process
environment or `.env`. PostgreSQL is the default backend.

To opt into the existing SQLite file for local-only work, set
`DATABASE_ENGINE=django.db.backends.sqlite3` and optionally
`DATABASE_NAME=db.sqlite3` in `.env` (or in the current process environment).
This does not delete or migrate the existing SQLite file. Never deploy with
`DEBUG=True` or the development-only fallback secret key.

Create the first Factory Admin from `backend/` with
`python manage.py create_factory_admin`. The command prompts for email, first and
last name, and a password entered without echo; it refuses to create another
Factory Admin if one already exists. Public registration always creates a
Wholesaler and never accepts a client-selected role. New registrations require a
security question and answer; the answer is normalized and password-hashed.

## Authentication

Send the access token on protected API requests:

```http
Authorization: Bearer <access-token>
```

Tokens expire after 30 minutes; refresh tokens expire after one day and are
rotated/blacklisted on refresh.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/auth/register/` | Register a wholesaler |
| POST | `/api/auth/login/` | Login with `email` and `password`; returns access/refresh tokens and user |
| POST | `/api/auth/refresh/` | Refresh an access token using `refresh` |
| POST | `/api/auth/logout/` | Blacklist a refresh token using `refresh` |
| GET, PATCH, PUT | `/api/auth/me/` | View or update the signed-in user's profile |
| GET, PUT | `/api/auth/security-question/` | View choices/current question or securely save an answer while signed in |
| POST | `/api/auth/password-reset/question/` | Start a security-question reset using an email address |
| POST | `/api/auth/password-reset/verify/` | Verify an answer and receive a short-lived reset token |
| POST | `/api/auth/password-reset/confirm/` | Set a new password with the reset token |

The profile endpoint does not allow users to change their role or approval
state. API errors use DRF's standard JSON responses and validation details.
Configure or update an account's recovery question from its Settings/Profile
page after signing in. Answers are normalized and password-hashed; reset
challenges expire after 10 minutes and allow at most five incorrect answers per account per hour.
Emails without a configured question and unknown emails receive the same
response. Existing accounts without a question can continue to log in but must
contact Groomix support to regain access if they cannot sign in.
List endpoints are paginated (20 items by default); supported search and
ordering fields are described below where relevant.

## API endpoints

All paths below are relative to `/api`. Protected endpoints require a JWT.

### Categories and products

| Method | Endpoint | Access |
| --- | --- | --- |
| GET, POST | `/categories/` | Authenticated read; Factory Admin create |
| GET, PUT, PATCH, DELETE | `/categories/{id}/` | Authenticated read; Factory Admin edit/deactivate |
| GET, POST | `/products/` | Authenticated read; Factory Admin create |
| GET, PUT, PATCH, DELETE | `/products/{id}/` | Authenticated read; Factory Admin edit/deactivate |

Product listing accepts `?category={id}`, `?search={text}`, and ordering by
`name`, `selling_price`, or `created_at`. Products record wholesale selling
price, manufacturing cost, units per box, and stock/reserved box counts.
Wholesalers see active products and categories only.

### Orders

| Method | Endpoint | Access |
| --- | --- | --- |
| GET, POST | `/orders/` | Wholesalers create and view their orders; Admin views all |
| GET | `/orders/{id}/` | Owner or Factory Admin |
| POST | `/orders/{id}/approve/` | Factory Admin |
| POST | `/orders/{id}/reject/` | Factory Admin |
| POST | `/orders/{id}/set_status/` | Factory Admin; JSON body includes `status` |
| POST | `/orders/{id}/cancel/` | Owning Wholesaler |

Order creation takes product IDs, quantities in boxes, and a payment mode
(`ADVANCE` or `CREDIT`); prices and totals are calculated from current server
data. Optional `redeem_points` and `notes` may be included. Order lines retain
product, price, cost, box-size, and quantity snapshots.

Admin status progression is validated. Approval reserves stock. Dispatch
removes the reserved quantity from stock. Approved, undispatched cancellation
releases reserved stock; dispatched orders cannot be cancelled and should use
the returns process. Rejection closes a pending order as `CANCELLED` because
the order status set does not include a separate rejected status.

### Payments

| Method | Endpoint | Access |
| --- | --- | --- |
| GET, POST | `/payments/` | Wholesalers submit and view their payments; Admin views all |
| GET | `/payments/{id}/` | Owner or Factory Admin |
| POST | `/payments/{id}/verify/` | Factory Admin |

Wholesalers submit payment records for approved orders. A submitted amount is
pending and does not change paid balances until an Admin verifies it. The
verification request includes `verified: true|false`; an Admin may provide a
`verified_amount` no greater than the submitted amount. No payment gateway is
connected.

### Credit

| Method | Endpoint | Access |
| --- | --- | --- |
| GET, POST | `/credit/requests/` | Wholesaler creates/views own requests; Admin views all |
| POST | `/credit/requests/{id}/decide/` | Factory Admin |
| GET | `/credit/me/` | Wholesaler's approved facility |
| GET | `/credit/entries/` | Wholesaler sees own ledger; Admin sees all |

An approval decision sets the limit, payment term, and facility validity.
Facility validity is checked separately from each order's payment due date.
Credit orders reserve available credit on approval; verified payments and
approved returns update the balance and credit ledger.

### Loyalty

| Method | Endpoint | Access |
| --- | --- | --- |
| GET | `/loyalty/settings/` | Any authenticated user |
| PUT, PATCH | `/loyalty/settings/` | Factory Admin |
| GET | `/loyalty/me/` | Wholesaler's balance and paginated transactions |
| GET | `/loyalty/transactions/` | Own ledger; Admin can view all or filter by `?wholesaler={id}` |
| POST | `/loyalty/adjustments/` | Factory Admin |

Default settings are a 10% reward budget from eligible gross profit, 100 points
per rupee, 1,000 minimum redemption points, a 20% maximum checkout discount,
and 12-month expiry.

For each order line, gross profit is `(selling price - manufacturing cost) ×
boxes`, with negative line profit treated as zero for rewards. The checkout
discount is subtracted from eligible profit. The budget percentage is converted
to points using the configured points-per-rupee rate. Points are awarded once
only after delivery and full verified payment. The ledger records earned,
redeemed, expired, refunded, reversed, and admin-adjustment entries.

### Rewards Store

| Method | Endpoint | Access |
| --- | --- | --- |
| GET, POST | `/rewards/items/` | Authenticated browse; Factory Admin creates |
| GET, PUT, PATCH, DELETE | `/rewards/items/{id}/` | Factory Admin manage/deactivate |
| GET, POST | `/rewards/redemptions/` | Own requests; Admin views all; Wholesaler creates |
| POST | `/rewards/redemptions/{id}/approve/` | Factory Admin |
| POST | `/rewards/redemptions/{id}/reject/` | Factory Admin |
| POST | `/rewards/redemptions/{id}/dispatch/` | Factory Admin |
| POST | `/rewards/redemptions/{id}/deliver/` | Factory Admin |

Reward stock is separate from sales inventory. Requesting a reward reserves its
stock and points. Rejection releases the reserved reward stock and refunds the
points through the loyalty ledger.

### Returns

| Method | Endpoint | Access |
| --- | --- | --- |
| GET, POST | `/returns/` | Wholesaler creates/views own requests; Admin views all |
| GET | `/returns/{id}/` | Owner or Factory Admin |
| POST | `/returns/{id}/review/` | Factory Admin |
| POST | `/returns/{id}/inspect/` | Factory Admin |

Returns are limited to delivered orders and must be requested within seven
days. Requests identify order lines and quantities. Admin review and inspection
record the decision and inspection result. Accepted returns can restock goods,
adjust credit, create a pending manual-refund record, and reverse proportionate
earned points.

## Main business workflows

1. A wholesaler registers and logs in. The first Factory Admin is provisioned
   with `python manage.py create_factory_admin`.
2. The wholesaler submits an order in boxes. The API looks up active products
   and calculates all prices, discounts, and totals itself.
3. Admin approval reserves inventory. Credit orders additionally require an
   active, valid facility with enough available credit.
4. Payment submissions remain pending until an Admin verifies them. Advance
   payment orders must be fully paid before processing.
5. Admin progresses an order through processing, dispatch, and delivery. A
   delivered, fully paid order can earn points once.
6. The wholesaler may spend available points on a future checkout discount or
   submit a Rewards Store redemption. Returns are reviewed and inspected
   separately, with applicable ledger reversals/refunds.

## Development checks

Run from `backend/` with the virtual environment active:

```powershell
python manage.py check
python manage.py makemigrations --check
python manage.py showmigrations
python manage.py test
```

With the default PostgreSQL configuration, Django's test runner creates and
removes a separate temporary database named `test_groomix_db`; the configured
role needs permission to create test databases. Confirm the engine before
testing with:

```powershell
python manage.py shell -c "from django.db import connection; print(connection.vendor, connection.settings_dict['NAME'])"
```

Use the secure `DB_PASSWORD` prompt above in the same terminal before running
the commands. To run tests on SQLite intentionally, set
`DATABASE_ENGINE=django.db.backends.sqlite3`; the printed vendor must then be
`sqlite`.

## Scope and limitations

- SQLite is supported as an explicit local-only option. Production deployment
  hardening is deferred.
- Payment recording and verification are manual workflows, not payment
  processing. Refunds are recorded as pending manual refunds; no provider
  actually transfers money.
- Business workspace frontend integration, email delivery, background
  scheduling, and production deployment configuration are not included in this
  phase. Authentication and security-question recovery are integrated in the
  existing React frontend.
- Loyalty expiry is applied when a wholesaler's balance is queried or points
  are spent, rather than by a scheduled background job.
- Credit eligibility criteria remain a manual Admin decision; configurable
  automated eligibility thresholds are not part of this phase.
