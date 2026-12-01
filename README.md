# MarketVerse — Django + SQL Marketplace

MarketVerse is an academic full-stack marketplace combining Fashion, Grocery and Food. The original visual design, responsive layouts and category themes are retained while persistence, authentication and business rules now run through Django and a normalized SQL database.

## Stack

- Frontend: HTML5, CSS3 and vanilla JavaScript
- Backend: Django 5.2
- Database: SQLite through Django ORM (models are portable to PostgreSQL/MySQL)
- Authentication: Django sessions and password hashing
- Images: Django `ImageField`/local media, with external URL fallback during migration
- Imports: validated `.xlsx` workbooks through openpyxl

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_marketverse
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Django's database admin is at `/admin/`; the separate MarketVerse inventory console is at `/dashboard/`. A superuser can access both. To grant the custom dashboard to another user, set their `role` to `admin` or enable staff status in Django admin.

## Important flows

- Customers can sign up/login, search and browse SQL-backed products, save addresses/wishlist items, keep a persistent cart, apply coupons, checkout with Cash on Delivery, review products, and track order history.
- Checkout recalculates prices from SQL, locks inventory with `select_for_update()`, validates stock, snapshots order items, reduces stock, records status history and clears the cart in one `transaction.atomic()` operation.
- Admins can add/deactivate inventory, upload local images, import the supplied Excel template idempotently by `productId`, manage orders/status history, or use Django admin for full model editing.
- Run `python manage.py seed_marketverse` repeatedly without duplicating seed records.

## Tests and checks

```bash
python manage.py check
python manage.py test
```

SQLite provides easy demonstration setup. To move to PostgreSQL/MySQL, change only `DATABASES` and install the relevant driver; application code uses Django ORM rather than database-specific SQL.

Firebase Authentication password hashes are not compatible with Django passwords. Existing real users must use a password-reset migration; this demo starts with new Django accounts. No Firebase credentials or SDKs are required.

## Code formatting

Install the development tools in the virtual environment:

```bash
pip install -r requirements-dev.txt
ruff check .
ruff format .
djlint templates --reformat --quiet
```

Python linting and Django template formatting settings are in `pyproject.toml`.
