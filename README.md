# Price Tracker (FastAPI + PostgreSQL)

REST API product price-tracking application built with Python, FastAPI, SQLAlchemy, and PostgreSQL 18, featuring manual price checks, automated scraping, and price history.

## Tech Stack
- API: FastAPI, Pydantic v2
- ORM & DB: SQLAlchemy, PostgreSQL 18 (`psycopg[binary]`)
- Scraping: `httpx`, `BeautifulSoup4`
- Testing: `pytest`

## Architecture & Files
- `main.py`: FastAPI endpoints, Pydantic validations, CRUD operations, `PATCH` with alert recalculation, price history, and scraping integration.
- `scraper.py`: Page fetching (`httpx`), price parsing (`BeautifulSoup`, meta tags, JSON-LD, currencies), and custom exceptions.
- `database.py`: SQLAlchemy engine, `SessionLocal`, `Base`, and the `get_db()` dependency (loading `DATABASE_URL` from `.env`).
- `models.py`: `Product` (including `url`) and `PriceHistory` (price-check history) models.
- `tests/test_scraper.py`: Unit tests for HTML price and currency extraction.
- `requirements.txt`: Dependencies installed in the `.venv` environment.
- `.env.example`: Example environment variables template (no secrets).
- `.env`: Local environment variables (not included in the repository; ignored via `.gitignore`).
- `.gitignore`: Excludes `.venv/`, `__pycache__/`, `.pytest_cache/`, and `.env`.

## Endpoints
- `GET /` — Health check
- `POST /products` — Create a product
- `GET /products` — List products
- `GET /products/{product_id}` — Get product details
- `PATCH /products/{product_id}` — Partially update a product & automatically recalculate `alert_triggered`
- `DELETE /products/{product_id}` — Delete a product
- `POST /products/{product_id}/check-price` — Manually record a price & evaluate alert
- `POST /products/{product_id}/scrape-price` — Scrape price automatically, update history & alert
- `GET /products/{product_id}/history` — Get product price history

## Local Setup & Run
1. Create and activate a virtual environment:
   `python -m venv .venv`
   `.\.venv\Scripts\Activate.ps1`

2. Install dependencies:
   `pip install -r requirements.txt`

3. Create `.env` from `.env.example` and set `DATABASE_URL` for PostgreSQL 18.

4. Start the API:
   `uvicorn main:app --reload`
   http://127.0.0.1:8000/docs

## Running Tests
`python -m pytest -v`

## Implementation Status (Roadmap)
- [x] Create the `price_tracker` database in PostgreSQL 18 and configure credentials / `pg_hba.conf`.
- [x] Install `sqlalchemy` and `psycopg[binary]`.
- [x] Configure the connection in `database.py` and define `Product` and `PriceHistory` models in `models.py`.
- [x] Wire `main.py` with SQLAlchemy (`Base.metadata.create_all`, CRUD, `PATCH` with alert recalculation, and history endpoints).
- [x] Move `DATABASE_URL` to an environment variable (`.env`) with an `.env.example` template.
- [x] Add price check/update logic (`check-price`, `scrape-price` with `httpx` / `BeautifulSoup`, and price history).
- [x] Add unit tests for the scraper with `pytest` (`tests/test_scraper.py`).