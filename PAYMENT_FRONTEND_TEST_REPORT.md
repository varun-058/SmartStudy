# PAYMENT_FRONTEND_TEST_REPORT.md

Date: 2026-11-26. Scope: Razorpay (test mode) checkout frontend.

> **Nothing in this report was executed.** The frontend developer works through a file-system connection only: no `manage.py`, no browser, no Razorpay test window. "Verified" below means *checked by reading the code on both sides*. Every row marked **NOT RUN** must be tested on your PC.

## What exists

| Piece | File | Status |
|---|---|---|
| "Buy Course" button (auth check, already-enrolled, free vs paid, invite-only, ₹ price) | `templates/learner_app/course_detail.html` | Implemented; reverses `learner:checkout` with `{% url … as %}` so it degrades safely |
| Checkout page (order summary, ₹ price from backend, test-mode notice, secure-payment copy, "Proceed to Payment") | `templates/learner_app/checkout.html` | Implemented |
| Checkout logic (create order → open Razorpay Checkout.js → verify → result page; cancel / failure / network handling; double-click guard) | `static/js/payments.js` | Implemented |
| Result states: success, failed, cancelled, refunded, pending (polls `api_payment_status` every 3 s up to ~60 s, then "still pending" with *Check again*) | `templates/learner_app/payment_result.html` | Implemented |
| Price shown in ₹ on cards, detail, checkout | `_course_card.html`, `course_detail.html` | Implemented |
| Price sort / Free-Paid filter in the catalog | `course_catalog.html` | Implemented |
| Admin payments page, instructor sales page | `admin_app/payment_list.html`, `instructor_app/sales_payments.html` | Built by Antigravity; not modified or re-verified by me |
| Learner **My Payments** list and printable **receipt** | — | **Not built.** The backend has no `my_payments` / `payment_receipt` routes, and the current requirements no longer list them. `payment_result.html` links to a receipt only if a `payment_receipt` route ever exists. |

## Contract match (read from `learner_app/urls.py` + `views.py`)

`checkout`, `api_payment_create_order`, `api_payment_verify`, `api_payment_cancel`, `api_payment_failed`, `api_payment_status`, `payment_result` all exist and the template context (`course`, `currency`, `amount`, `test_mode`, `razorpay_ready`) matches what `checkout.html` uses. `enroll_course` now sends PAID courses to checkout (the earlier free-access hole is closed).

## Security properties (by design / by reading)

- Amount, order id and key id come only from the server; the browser sends only `course_slug`.
- No secret appears in any template or script; only the public key id reaches the browser.
- The Checkout success callback is **not** trusted: the three Razorpay fields are POSTed to `api_payment_verify`; on any doubt (network error, non-success) the user lands on `payment_result`, which shows the server's status.
- Double-clicking is blocked in the page (`busy` flag + disabled button) and by the backend's reuse of a recent `CREATED` order.
- All dynamic text is set with `textContent`.

## Backend concerns found (for Antigravity)

1. `api_payment_create_order`: if the Razorpay API call fails (network, bad keys) the code silently falls back to a **made-up `order_…` id**. Checkout.js then opens with an order Razorpay doesn't know and fails confusingly. Return `503 payments_unavailable` instead (keep the simulated id only for an explicit placeholder-key dev mode).
2. A payment that is `PAID` must only come from a verified signature or verified webhook — confirm `api_payment_verify` rejects mismatched order/learner and duplicate payment ids.
3. No `razorpay_webhook`: a learner who pays and closes the tab depends on the polling page / `api_payment_status` reconciling with Razorpay.

## Test matrix — all NOT RUN

| # | Scenario | Expected | Result |
|---|---|---|---|
| 1 | Open a paid course while logged out | "Sign in to buy this course" → login → returns to the course | NOT RUN |
| 2 | Click Buy Course while logged in | Checkout page with ₹ amount and test-mode banner | NOT RUN |
| 3 | Proceed to Payment, card `4111 1111 1111 1111` | Checkout opens → success → verify → result page "Payment successful"; course appears in My Courses | NOT RUN |
| 4 | UPI `failure@razorpay` | Inline failure message; closing the window → result "Payment failed" + Retry | NOT RUN |
| 5 | Close the Razorpay window | `api_payment_cancel` → result "Payment cancelled — no access granted" | NOT RUN |
| 6 | Turn network off after paying | Result page "Checking your payment…", then "still pending" with *Check again* — never "failed" | NOT RUN |
| 7 | Double-click Proceed | Exactly one order | NOT RUN |
| 8 | Already purchased course | "Continue learning" instead of Buy | NOT RUN |
| 9 | Free course | Existing free enrolment | NOT RUN |
| 10 | Tamper with `razorpay_signature` | Backend rejects; no enrolment | NOT RUN |
| 11 | Light / dark / 375 px | Checkout and result readable, no overflow | NOT RUN |
| 12 | Console / terminal errors | none | NOT RUN |

Needs internet for `https://checkout.razorpay.com/v1/checkout.js` and real test keys in `.env` (`RAZORPAY_KEY_ID=rzp_test_…`, `RAZORPAY_KEY_SECRET=…`).

## Update 2026-11-27 — My Payments & receipt

| # | Scenario | Expected | Result |
|---|---|---|---|
| 13 | Open **My Payments** (account menu) after a test purchase | The payment appears with ₹ amount, date, status badge with icon, reference; totals correct; search by course/receipt/reference and status filter work; pagination at >10 rows | NOT RUN |
| 14 | Click **Receipt** on a PAID row; **Print / save as PDF** | Branded receipt (learner, course, amount, currency, status, date, order + Razorpay payment reference); prints cleanly in light and dark mode | NOT RUN |
| 15 | Open another learner's receipt URL; open a non-PAID payment's receipt URL | 404 for another learner's; redirect to the payment result page for non-PAID | NOT RUN |

The "My Payments / receipt not built" row in the earlier table is superseded: both pages now exist (frontend-added routes in `learner_app/page_views.py`).
