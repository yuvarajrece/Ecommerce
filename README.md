# E-commerce API (Django + DRF)

A JWT-authenticated REST API covering users, products, cart, orders, and payments.

## Setup

```bash
python -m venv venv
source venv/bin/activate            # venv\Scripts\activate on Windows
pip install -r requirements.txt

cp .env.example .env                # then fill in real values
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Requires a running PostgreSQL instance matching the `DB_*` values in `.env`.

## Running tests

```bash
python manage.py test
```

## Apps

- **users** — registration, JWT login/refresh, profile, password change, admin user management
- **products** — categories and products, admin-managed, search/ordering/filtering
- **cart** — per-customer cart with stock-aware add/update/remove
- **orders** — checkout (cart → order, decrements stock), cancellation (restores stock), admin status updates
- **payments** — payment initiation per order, admin status updates (marks `paid_at` on success)

## Fixes made in this pass

1. **`success_response()` always returned `"success": true`, even for 4xx errors** (used throughout cart/orders/payments for things like "out of stock" or "cart is empty"). It now sets `success` based on the actual status code, so error responses are no longer mislabeled as successful.
2. **Registration allowed clients to set `role: "ADMIN"`**, granting themselves admin access. `role` was removed from the public serializer entirely; new accounts are always created as `CUSTOMER`.
3. **Hardcoded secrets** — `SECRET_KEY`, the Postgres password, `DEBUG`, `ALLOWED_HOSTS`, and CORS settings were committed in plaintext in `settings.py`. These now load from environment variables via `python-decouple`, with a `.env.example` template and safe local-dev fallbacks. **The old Postgres password should be rotated**, since it was previously committed in plaintext.
4. **No `requirements.txt`** existed, so the project couldn't be installed from a clean checkout. Added one with pinned major versions.
5. **All `tests.py` files were empty stubs.** Added real test coverage for the core flows in every app (registration/role escalation, auth, product permissions, cart stock limits, checkout/cancel stock accounting, payment initiation and duplicate-payment prevention).

## Notes / things to consider before production

- `DEBUG` now defaults to `False`; set it explicitly to `True` in your local `.env`.
- Rotate the Postgres password that was previously hardcoded in source control.
- `CORS_ALLOW_ALL_ORIGINS` still defaults to `True` for convenience; lock this down via `.env` for any real deployment.
