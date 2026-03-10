# API Health Monitoring System

A production-ready backend service built with **FastAPI** + **PostgreSQL** that periodically monitors registered API endpoints, tracks uptime, response times, and raises incidents when things go wrong.

---

## Features

| Feature | Detail |
|---|---|
| **Endpoint Registration** | Register any HTTP endpoint to monitor |
| **Periodic Health Checks** | APScheduler runs checks every 60 seconds (configurable) |
| **Incident Detection** | Flags non-200 responses or responses > 2s |
| **REST API** | Full CRUD + status + incidents + analytics |
| **Manual Trigger** | Run a health check on demand via API |
| **Analytics** | Per-endpoint uptime %, avg/min/max response times |
| **PostgreSQL** | Full history persisted via SQLAlchemy ORM |
| **Alembic** | Database migrations included |
| **Docker** | Ready-to-run docker-compose setup |

---

## Project Structure

```
api-health-monitor/
├── app/
│   ├── main.py                  # FastAPI app, lifespan, middleware
│   ├── core/
│   │   ├── config.py            # Pydantic settings from .env
│   │   ├── database.py          # SQLAlchemy engine, session, Base
│   │   └── logging.py           # Structured logging setup
│   ├── models/
│   │   ├── endpoint.py          # Endpoint ORM model
│   │   ├── health_check.py      # HealthCheck ORM model
│   │   └── incident.py          # Incident ORM model
│   ├── routes/
│   │   ├── schemas.py           # Pydantic request/response schemas
│   │   ├── endpoints.py         # CRUD for monitored endpoints
│   │   ├── status.py            # Current status of endpoints
│   │   ├── incidents.py         # Incident log viewer
│   │   ├── analytics.py         # Uptime & performance analytics
│   │   └── checks.py            # Manual trigger + check history
│   ├── services/
│   │   └── monitoring.py        # Core check logic + persistence
│   └── scheduler/
│       └── jobs.py              # APScheduler background job
├── alembic/                     # Database migrations
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── .env.example
```

---

## Quick Start

### Option A — Docker Compose (recommended)

```bash
# 1. Clone / enter project
cd api-health-monitor

# 2. Start PostgreSQL + app
docker-compose up --build

# 3. Visit the interactive API docs
open http://localhost:8000/docs
```

### Option B — Local Development

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# Edit .env — set DATABASE_URL to your PostgreSQL instance

# 4. Run migrations
alembic upgrade head

# 5. Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `postgresql://postgres:password@localhost:5432/api_health_monitor` | PostgreSQL connection string |
| `CHECK_INTERVAL_SECONDS` | `60` | How often to check all endpoints |
| `RESPONSE_TIME_THRESHOLD_SECONDS` | `2.0` | Max acceptable response time |
| `DEBUG` | `false` | Enable verbose logging |

---

## API Reference

### Base URL: `http://localhost:8000/api/v1`

| Method | Path | Description |
|---|---|---|
| `POST` | `/endpoints/` | Register a new endpoint |
| `GET` | `/endpoints/` | List all endpoints |
| `GET` | `/endpoints/{id}` | Get endpoint details |
| `PATCH` | `/endpoints/{id}` | Update name / description / active |
| `DELETE` | `/endpoints/{id}` | Delete endpoint + all history |
| `GET` | `/status/` | Current status of all endpoints |
| `GET` | `/status/{id}` | Current status of one endpoint |
| `GET` | `/incidents/` | List incidents (filterable, paginated) |
| `GET` | `/incidents/{id}` | Get incident details |
| `GET` | `/analytics/` | Overall uptime & performance summary |
| `GET` | `/analytics/{id}` | Per-endpoint analytics |
| `POST` | `/checks/{id}/run` | Manually trigger a health check |
| `GET` | `/checks/{id}/history` | Recent check history for an endpoint |

---

## Usage Examples

### Register an endpoint

```bash
curl -X POST http://localhost:8000/api/v1/endpoints/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "GitHub API",
    "url": "https://api.github.com",
    "method": "GET",
    "description": "GitHub public API root"
  }'
```

### View current status of all endpoints

```bash
curl http://localhost:8000/api/v1/status/
```

### Get incident logs

```bash
curl "http://localhost:8000/api/v1/incidents/?limit=20&offset=0"
```

### View analytics

```bash
curl http://localhost:8000/api/v1/analytics/
```

### Manually trigger a check

```bash
curl -X POST http://localhost:8000/api/v1/checks/1/run
```

---

## Incident Types

| Type | Cause |
|---|---|
| `status_code` | Response code was not 200 |
| `slow_response` | Response took longer than threshold |
| `status_code_and_slow_response` | Both of the above |
| `connection_error` | Timeout or connection failure |

---

## Database Schema

```
endpoints
  id, name, url, method, description, is_active, created_at, updated_at

health_checks
  id, endpoint_id → endpoints, status_code, response_time_ms,
  is_healthy, error_message, checked_at

incidents
  id, endpoint_id → endpoints, incident_type, status_code,
  response_time_ms, description, occurred_at
```

---

## Interactive Docs

- **Swagger UI**: http://localhost:8000/docs  
- **ReDoc**: http://localhost:8000/redoc
