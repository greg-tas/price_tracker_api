# Price Tracker (FastAPI + PostgreSQL)

REST API εφαρμογή παρακολούθησης τιμών προϊόντων (Price Tracker) με Python, FastAPI, SQLAlchemy και PostgreSQL 18, με χειροκίνητο έλεγχο, αυτόματο scraping και ιστορικό τιμών.

## Tech Stack
- API: FastAPI, Pydantic v2
- ORM & DB: SQLAlchemy, PostgreSQL 18 (`psycopg[binary]`)
- Scraping: `httpx`, `BeautifulSoup4`
- Testing: `pytest`

## Αρχιτεκτονική & Αρχεία
- `main.py`: FastAPI endpoints, Pydantic validations, CRUD, `PATCH` με επανυπολογισμό alert, ιστορικό τιμών και κλήση scraping.
- `scraper.py`: Ανάκτηση σελίδων (`httpx`), parsing τιμών (`BeautifulSoup`, meta tags, JSON-LD, νομίσματα) και custom εξαιρέσεις.
- `database.py`: SQLAlchemy engine, `SessionLocal`, `Base` και dependency `get_db()` (με φόρτωση `DATABASE_URL` από `.env`).
- `models.py`: Μοντέλα `Product` (με πεδίο `url`) και `PriceHistory` (ιστορικό ελέγχων τιμής).
- `tests/test_scraper.py`: Unit tests για την εξαγωγή τιμής και νομίσματος από HTML.
- `requirements.txt`: Εγκατεστημένες εξαρτήσεις του περιβάλλοντος `.venv`.
- `.env.example`: Παράδειγμα μεταβλητών περιβάλλοντος (χωρίς ευαίσθητα στοιχεία).
- `.env`: Τοπικές μεταβλητές περιβάλλοντος (δεν περιλαμβάνεται στο repository, εξαιρείται από το `.gitignore`).
- `.gitignore`: Εξαίρεση `.venv/`, `__pycache__/`, `.pytest_cache/` και `.env`.

## Endpoints
- `GET /` — Health check
- `POST /products` — Δημιουργία προϊόντος
- `GET /products` — Λίστα προϊόντων
- `GET /products/{product_id}` — Λεπτομέρειες προϊόντος
- `PATCH /products/{product_id}` — Μερική ενημέρωση προϊόντος & αυτόματος επανυπολογισμός `alert_triggered`
- `DELETE /products/{product_id}` — Διαγραφή προϊόντος
- `POST /products/{product_id}/check-price` — Χειροκίνητη καταγραφή τιμής & έλεγχος alert
- `POST /products/{product_id}/scrape-price` — Αυτόματο scraping τιμής, ενημέρωση ιστορικού & alert
- `GET /products/{product_id}/history` — Ιστορικό τιμών προϊόντος

## Τοπική Εγκατάσταση & Εκκίνηση
1. Δημιουργία και ενεργοποίηση εικονικού περιβάλλοντος:
   `python -m venv .venv`
   `.\.venv\Scripts\Activate.ps1`

2. Εγκατάσταση εξαρτήσεων:
   `pip install -r requirements.txt`

3. Δημιουργία `.env` από το `.env.example` και συμπλήρωση του `DATABASE_URL` για το PostgreSQL 18.

4. Εκκίνηση API:
   `uvicorn main:app --reload`
   http://127.0.0.1:8000/docs

## Εκτέλεση Tests
`python -m pytest -v`

## Κατάσταση Υλοποίησης (Roadmap)
- [x] Δημιουργία βάσης δεδομένων `price_tracker` στο PostgreSQL 18 και ρύθμιση credentials / `pg_hba.conf`.
- [x] Εγκατάσταση `sqlalchemy` και `psycopg[binary]`.
- [x] Ρύθμιση σύνδεσης στο `database.py` και ορισμός μοντέλων `Product` και `PriceHistory` στο `models.py`.
- [x] Σύνδεση του `main.py` με το SQLAlchemy (`Base.metadata.create_all`, CRUD, `PATCH` με επανυπολογισμό alert & history endpoints).
- [x] Μεταφορά του `DATABASE_URL` σε μεταβλητή περιβάλλοντος (`.env`) με πρότυπο `.env.example`.
- [x] Λογική ελέγχου / ενημέρωσης τιμών (`check-price`, `scrape-price` με `httpx` / `BeautifulSoup` και ιστορικό τιμών).
- [x] Unit tests για το scraper με `pytest` (`tests/test_scraper.py`).