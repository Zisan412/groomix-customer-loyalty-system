# Groomix Business Assumptions

This document separates rules that are present in the current code from ideas
that are not implemented. A rule marked **Implemented** is supported by the
backend model, serializer, service, view, or frontend code; it is not proof that
the business owner has formally approved the rule. Items marked **Planned /
confirmation required** need a business decision before implementation.

## Business and account scope

| Assumption or rule | State | Why this was chosen / evidence |
| --- | --- | --- |
| Groomix is represented as one manufacturing factory with Factory Admin users and wholesale buyers. | Implemented | The custom user roles are `ADMIN` and `WHOLESALER`; the Admin role is described as the Factory Admin. This matches the single-factory project scope. |
| Public registration creates a wholesaler, not an Admin. | Implemented | The registration serializer assigns `WHOLESALER` regardless of submitted role data. This prevents a public signup from granting factory privileges. |
| New public registrations are approved immediately. | Implemented | Registration sets `is_approved=True`, and the user model also defaults to approved. A manual approval queue is not part of this path. |
| The first Factory Admin is provisioned through a management command, not public signup. | Implemented | `create_factory_admin` prompts for identity and a hidden password, validates it, hashes it through Django, and refuses to create an Admin if one already exists. The database does not enforce a global one-Admin limit. |
| A wholesaler has at most one credit facility. | Implemented | `CreditFacility.wholesaler` is a one-to-one relationship; one facility can therefore track one buyer's limit and balance. |
| The interface and business examples use Indian rupees and India Standard Time. | Implemented in configuration/UI, not stored as per-record currency | The Django time zone is `Asia/Kolkata`, and the frontend formats amounts with `₹` and the `en-IN` locale. Backend amounts are decimals without a currency column, so the current deployment assumes one currency. |

## Products, boxes, orders, stock, and cancellations

| Assumption or rule | State | Why this was chosen / evidence |
| --- | --- | --- |
| Wholesalers buy whole boxes; units inside a box are product information, not an order quantity. | Implemented | Product stock and order quantities use boxes; `units_per_box` is retained for display and order snapshots. This matches the stated box-based wholesale model. |
| Product price and total are calculated by the server, not trusted from the browser. | Implemented | Order creation loads current active products and calculates totals from backend prices. This protects totals from client-side edits. |
| An order line preserves its product name, selling price, manufacturing cost, and units-per-box values at order time. | Implemented | `OrderItem` stores these snapshots so later catalog changes do not rewrite historical order values or profit calculations. |
| Orders begin pending review and inventory is reserved only after Admin approval. | Implemented | Approval checks available stock and increments `reserved_boxes`; an order being submitted alone does not reserve stock. |
| Dispatch is the point at which reserved product boxes leave saleable stock. | Implemented | Dispatch subtracts the quantity from both stock and reserved boxes. No separate inventory movement ledger exists. |
| Pending or approved orders can be cancelled before dispatch; dispatched or delivered orders must use the return workflow. | Implemented | The cancellation service blocks dispatched/delivered orders. Cancellation releases reservations and reverses checkout points where applicable. |
| An Admin rejection closes a pending order using the `CANCELLED` status. | Implemented | The order service uses cancellation for rejection; there is no separate rejected status in the current model choices. |
| Product and category deletion is generally represented by deactivation rather than physical deletion. | Implemented for API delete actions | Catalog API delete actions set `is_active=False`, which preserves linked order history and hides inactive entries from wholesalers. |
| Taxes, shipping charges, delivery pricing, and a final tax invoice are not calculated by the backend. | Planned / confirmation required | The demo checkout says delivery and taxes are calculated later, but order models and services do not currently implement those amounts. Confirm tax and delivery rules before connecting checkout. |
| Stock receipts, warehouse locations, stock adjustments with audit history, and automatic replenishment are not implemented. | Planned / confirmation required | The current product record has stock and reserved-box counts, but no stock movement or purchase/receiving entity. |

## Payments and credit

| Assumption or rule | State | Why this was chosen / evidence |
| --- | --- | --- |
| Payments are submitted as records and manually verified by a Factory Admin; the system does not charge a payment method. | Implemented | A submitted payment is pending and does not change `paid_amount` until Admin verification. No payment gateway integration exists. |
| A payment may be verified for less than or equal to the submitted amount, allowing partial payments. | Implemented | The verification API accepts an optional `verified_amount` and checks it against the submitted amount and remaining order balance. |
| An order can be processed after an advance payment only when it is fully paid. | Implemented | The order status transition validates the paid amount for advance orders. |
| Credit is granted only after an Admin approves a request and creates or updates the wholesaler's facility. | Implemented | Eligibility and limits are manually decided; automated credit scoring is absent. This keeps the existing workflow explicitly review-based. |
| Credit facilities have both a validity date range and a payment term; an approved credit order charges the facility and receives a due date. | Implemented | Approval checks facility activity, validity, and available balance; then records a charge and calculates the due date. |
| Verified payments and approved returns reduce credit balance through ledger entries. | Implemented | `CreditEntry` records charges, payments, and adjustments for auditability. |
| Refunds are represented as pending manual refund records; Groomix staff still issue the money outside this application and can verify the record afterward. | Implemented | There is no refund provider or automated transfer. |
| Payment methods, settlement rules, gateway fees, bank reconciliation, chargebacks, and payment proof uploads are not integrated. | Planned / confirmation required | The current API stores a method/reference/note and supports manual review only. A real provider and operational process must be selected before claiming online payment support. |

## Loyalty points and reward redemption

| Assumption or rule | State | Why this was chosen / evidence |
| --- | --- | --- |
| Default settings are a 10% reward budget from eligible gross profit, 100 points per rupee, 1,000 minimum checkout-redemption points, a 20% maximum checkout discount, and 12-month expiry. | Implemented defaults; Factory Admin can update settings | These are model defaults and are configurable; they are not immutable business constants. |
| Points are earned only after an order is delivered and fully paid, and one earned award is allowed per order. | Implemented | A signal/service checks delivery and payment and a database uniqueness constraint prevents duplicate order awards. |
| Points are based on saved order-line gross profit, with negative line profit floored at zero; a checkout discount is subtracted before applying the reward budget. | Implemented | The service uses the order snapshots, converts the configured reward budget to points, and rounds down to whole points. |
| A points balance is derived from the transaction ledger rather than stored as an independently editable balance. | Implemented | Earn, redeem, expire, refund, reversal, and adjustment entries are used to calculate available points. |
| Checkout points cannot exceed the buyer's available balance, fall below the configured minimum, exceed the configured discount ceiling, or reduce an order total to zero. | Implemented | The redemption service validates each limit server-side. |
| Expired points are applied when the balance is queried or points are spent; there is no scheduled expiry worker. | Implemented | `available_points` invokes expiry processing on demand. A background scheduler is not configured. |
| Reward-store inventory is separate from product sales inventory. | Implemented | Reward items have their own stock and reserved quantities. |
| A reward request reserves one reward item and deducts its points immediately; rejection returns the points and releases the reservation; dispatch reduces physical reward stock. | Implemented | The redemption service creates ledger entries and updates the separate reward inventory. |
| Reward shipment is tracked by Admin-entered status, not a carrier integration. | Implemented | The API supports approval, dispatch, and delivery status transitions, but no courier or shipment service is connected. |
| Reward catalogue sourcing, delivery fees, and fulfillment SLAs are not specified in the system. | Planned / confirmation required | Current reward entities hold descriptions, points cost, and inventory only. |

## Returns

| Assumption or rule | State | Why this was chosen / evidence |
| --- | --- | --- |
| A return can be requested only for a delivered order and within seven days of delivery. | Implemented | The return service enforces both conditions. The seven-day window is a configured rule in code, not a confirmed legal or customer policy. |
| Return requests identify order lines and quantities, and the total non-rejected requests cannot exceed the delivered quantity. | Implemented | The service validates ownership, line membership, duplicate lines, and quantities. |
| Factory Admin reviews a return and records an inspection result; the inspection decides whether boxes are restocked. | Implemented | Review and inspection are separate API actions; the `restock` input controls stock addition. |
| The return value is prorated from the order-line selling price and shares of checkout discount. | Implemented | The service calculates a proportional discount and applies the resulting amount to credit and/or manual refund handling. |
| Returns reverse a proportion of points attributable to returned gross profit when an earned award exists. | Implemented | The service calculates a proportional point reversal from saved order-line margins. |
| Return-related financial and point changes are recorded as ledger entries rather than deleting the original order/payment history. | Implemented | The code creates credit, payment, and loyalty records and retains the original records. |
| Warranty, damaged-goods evidence, per-product return policy, return shipping, and automatic refund settlement are not implemented. | Planned / confirmation required | The current workflow has a reason and inspection result but does not define those policies or integrate logistics/payments. |

## Fraud prevention and account security

| Assumption or control | State | Why this was chosen / evidence |
| --- | --- | --- |
| The authenticated backend role, not a browser-selected role, authorizes protected operations. | Implemented | DRF permissions check the user role; public registration assigns the wholesaler role server-side. Frontend route protection is only a UX layer. |
| Django handles password hashing and password validation. | Implemented | Registration and Admin provisioning use Django's password APIs and configured validators. |
| Security answers are trimmed, case-normalized, and stored as one-way Django password hashes; the hash is not serialized to the client. | Implemented | Registration, Profile/Settings setup, and reset verification share the normalization/hash behavior. |
| Password reset uses short-lived random challenges and reset tokens stored as hashes, with a five-attempt-per-account-per-hour limit. | Implemented | Reset challenges expire after ten minutes, attempts are counted, and reset tokens are hashed in storage. |
| Successful password reset blacklists outstanding refresh tokens where the token blacklist app has them recorded. | Implemented | The reset confirmation flow blacklists outstanding refresh tokens for the account. |
| Unknown email addresses and accounts without a configured question receive the same explanatory `detail` text. | Partially implemented | The response still differs in `challenge_id` and `question` when a configured account exists, so the current API can reveal whether an email has a configured question. This is a known account-enumeration risk to address before production. |
| Login throttling, IP/device risk scoring, multi-factor authentication, suspicious-order detection, chargeback workflows, and an audit log for all Admin edits are not implemented. | Planned / confirmation required | The project has role checks and selected business ledgers, but no general fraud-prevention or security-event subsystem. |
| JWTs are short-lived access tokens with rotating, blacklisted refresh tokens. | Implemented | Django settings configure a 30-minute access lifetime, one-day refresh lifetime, rotation, and blacklist-after-rotation. |
| The frontend keeps the access token in memory and optionally stores the refresh token in `sessionStorage` for the current browser tab. | Implemented | This reduces persistence compared with local storage, but browser-side storage is still accessible to same-origin JavaScript; production deployment should review the token-storage threat model. |

## Planned work and decisions requiring confirmation

The following should not be represented as completed functionality:

- Connecting workspace pages to the existing catalog, order, payment, credit,
  loyalty, reward, and return APIs.
- Implementing a wholesaler directory/list endpoint and real report/analytics
  endpoints; neither is registered in the current API URL configuration.
- Tax, delivery, invoice, payment gateway, and refund-provider rules.
- Inventory receiving and a stock-movement audit trail.
- Automated credit eligibility, fraud detection, login throttling, and a
  general-purpose security audit log.
- Confirming whether public wholesaler accounts should remain automatically
  approved and whether the seven-day return window and loyalty defaults are
  the intended production policies.

