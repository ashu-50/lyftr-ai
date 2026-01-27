# Lyftr AI — Backend Assignment

Containerized FastAPI service that ingests WhatsApp-like webhook messages exactly once, exposes query & analytics APIs, emits structured logs, and exports Prometheus-style metrics.

---

## 🚀 Features

- **POST /webhook**
  - HMAC-SHA256 signature verification
  - Exactly-once ingestion (DB-level idempotency)
  - Proper HTTP semantics (401 / 422 / 200)
- **GET /messages**
  - Pagination (`limit`, `offset`)
  - Filtering (`from`, `since`, `q`)
  - Deterministic ordering
- **GET /stats**
  - Aggregate analytics
- **GET /metrics**
  - Prometheus-compatible counters
- **Health probes**
  - `/health/live`
  - `/health/ready`
- **Structured JSON logging**
  - One log line per request
- **Docker + Docker Compose**
  - SQLite with persistent volume
  - 12-factor environment configuration

---

## 🛠 Tech Stack

- Python 3.12
- FastAPI
- Pydantic v2
- SQLite
- Docker & Docker Compose
- Prometheus-style metrics (text exposition)

---

## ⚙️ Configuration (12-Factor)

All configuration is via environment variables:

| Variable | Description |
|--------|------------|
| `DATABASE_URL` | SQLite DB path (e.g. `sqlite:////data/app.db`) |
| `WEBHOOK_SECRET` | HMAC secret for webhook verification |
| `LOG_LEVEL` | Logging level (default: INFO) |

❗ `WEBHOOK_SECRET` is mandatory.  
If missing, `/health/ready` will return **503**.

---

## ▶️ Running with Docker Compose (Recommended)

### 1️⃣ Set environment variable

```bash
export WEBHOOK_SECRET="devsecret"
