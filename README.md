# Nifty 100 Financial Intelligence Platform

A high-performance financial intelligence platform for the Nifty 100 — India's top 100 publicly listed companies. This project integrates automated ETL pipelines, an ML-based scoring engine, a clean PostgreSQL star-schema data warehouse, Django web analytics dashboards, and a secure REST API for channel partners.

---

## Project Structure

```
├── bluestock/              # Django Web Application & REST API
│   ├── accounts/           # User profiles, Partner API accounts, tiers
│   ├── api_management/     # HMAC authentication, Redis throttling
│   ├── bluestock/          # Project configurations, settings, Celery setup
│   ├── companies/          # Ticker profiles, financial statements serializers, API views
│   ├── dashboard/          # Public investor templates & analytics views
│   ├── ml_engine/          # Celery automated scoring tasks & webhook alert queues
│   ├── templates/          # Glassmorphic dark-mode HTML templates
│   ├── tests/              # 100% passing PyTest suite (auth, rate limits, APIs)
│   └── manage.py           # Django management script
├── data/
│   ├── raw/                # Extracted CSVs from SQL dump
│   ├── clean/              # Normalized, transformed financial data
│   └── sector_mapping.csv  # Mapping of tickers to 13 target sectors
├── etl/
│   ├── 01_extract_from_mysql.py # CSV extractor from raw dump
│   ├── 02_clean_and_transform.py # Data engineering, normalization, financial ratios
│   ├── 03_load_to_warehouse.py   # Postgres upsert and schema check loader
│   └── schema.sql                # PostgreSQL Star Schema definition
├── notebooks/
│   ├── 01_eda.ipynb              # Exploratory Data Analysis & visual stats
│   ├── 02_health_scoring.ipynb   # 6-dimension ML scoring logic
│   ├── 03_anomaly_detection.ipynb # Multivariate Isolation Forest anomaly detector
│   ├── 04_sector_clustering.ipynb # K-Means company clustering and PCA plotting
│   ├── 05_peer_comparison.ipynb   # Cosine similarity peer comparison
│   ├── 06_trend_forecasting.ipynb # Linear sales forecasting model
│   ├── run_eda.py                 # Automated EDA execution runner
│   └── run_ml_engines.py          # Automated ML notebooks execution runner
├── powerbi/
│   ├── dashboard_layouts.md      # Detailed visual spec layouts for 7 dashboards
│   └── dax_measures.md           # Copy-pasteable library of 25+ DAX measures
├── requirements.txt              # Project Python packages
└── .env                          # Configuration credentials (git ignored)
```

---

## Features

### 1. Data Engineering & Star Schema DWH (Stream B)
- Parses MariaDB/MySQL dumps, normalizes irregular period labels (`Mar-24`, `TTM`, `2024.5`), standardizes banking leverage metrics, and performs idempotent upserts (`ON CONFLICT DO UPDATE`) in a PostgreSQL star schema database consisting of 4 dimensions and 7 facts.

### 2. Python ML Analytics Engine (Stream B)
- **Financial Health Scoring**: Computes a 0-100 overall score across 6 key categories (Profitability, Growth, Leverage, Cash Flow, Dividend, Trend).
- **Isolation Forest Anomalies**: Unsupervised multivariate outlier detection flagging anomalies in P&L relationships.
- **Strategic K-Means Clustering**: Clusters companies into 5 cohorts based on sales, profitability, and margins, visualized using Principal Component Analysis (PCA).
- **Peer Similarity Matcher**: Runs cosine similarity calculations on standardized leverage and scale metrics to pair matching companies.
- **Subprocess Automation**: Celery executes the Jupyter kernel execution loop programmatically to run these notebooks on a recurring schedule.

### 3. REST API with Partner Security (Stream C)
Exposes programmatic endpoints for partner systems:
- `GET /api/partner/v1/companies/` — List all tickers.
- `GET /api/partner/v1/companies/{symbol}/full/` — Unified company profile, multi-year financial statements, and historical ML scores.
- `GET /api/partner/v1/screener/` — Multi-metric screen (Sector, Sales, D/E, Health Score).
- `GET /api/partner/v1/scores/` — Get latest overall scores.

#### HMAC-SHA256 Signature Verification
To request APIs, partners include security headers:
- `X-API-Key-ID`: The partner's unique key identifier.
- `X-Timestamp`: Unix epoch integer of the request. Requests older than 5 minutes are rejected.
- `X-Nonce`: A random UUID. Nonces are recorded in Redis for 5 minutes; duplicate nonces reject requests to block replay attacks.
- `X-Signature`: Hex digest of `HMAC-SHA256(SecretKey, Message)` where:
  `Message = API_Key_ID + ":" + Timestamp + ":" + Nonce + ":" + RequestPath + ":" + RequestBody`

#### Redis Throttling Limits
API endpoints are rate-limited on Redis atomic counters based on partner subscriptions:
- **BASIC**: 100 req/hour, 1,000 req/day
- **PRO**: 3,600 req/hour, 50,000 req/day
- **ENTERPRISE**: 60,000 req/hour, unlimited req/day

### 4. Celery Webhook Dispatcher (Stream C)
- When scoring runs finish, Celery checks if overall scores changed for any Nifty 100 tickers.
- For updated scores, Celery dispatches secure POST webhooks to subscribed endpoints, signed using the partner's webhook secret key in the `X-Webhook-Signature` header.

### 5. Premium Dashboard UI (Stream C)
- Sleek glassmorphism dark-theme dashboard.
- Search-to-auto-complete, interactive range filters, multi-metric radar comparisons via Chart.js, and javascript-toggled multi-year P&L, balance sheet, and cash flow statement matrices.

---

## Quick Start & Setup

### 1. Prerequisites
- Python 3.13+
- PostgreSQL 18
- Redis Server (local or cloud)

### 2. Environment Configuration
Create a `.env` file in the project root:
```env
SECRET_KEY=your-django-secret-key
DATABASE_URL=postgresql://<username>:<password>@localhost:5432/bluestock_dw
REDIS_URL=redis://localhost:6379/0
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

### 3. Setup Environment & DWH Load
```powershell
# Create & Activate Virtual Environment
python -m venv venv
venv\Scripts\activate

# Install Dependencies
pip install -r requirements.txt

# Execute ETL Pipeline (Extract, Clean, Load DWH)
python etl/01_extract_from_mysql.py
python etl/02_clean_and_transform.py
python etl/03_load_to_warehouse.py

# Run ML Notebook Pipeline
python notebooks/generate_ml_notebooks.py
python notebooks/run_ml_engines.py
```

### 4. Run Django Server & Celery
```powershell
# Run Migrations
cd bluestock
..\venv\Scripts\python.exe manage.py migrate

# Create Admin User (for registration / partner creation)
..\venv\Scripts\python.exe manage.py createsuperuser

# Start Web Server
..\venv\Scripts\python.exe manage.py runserver

# In a separate terminal, start the Celery Worker
..\venv\Scripts\celery.exe -A bluestock worker --loglevel=info
```

### 5. Running the Test Suite
Ensure you are in the `bluestock/` directory containing `pytest.ini` and execute:
```powershell
..\venv\Scripts\pytest.exe -v
```
All 11 tests (HMAC Auth, Redis Rate limiting, REST API view responses) will execute in-memory via transactional mock connections.
