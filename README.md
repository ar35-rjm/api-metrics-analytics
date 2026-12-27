# API Metrics Analytics

A FastAPI service that records a metric for every request, and a pandas ETL that turns those metrics into KPIs per endpoint.

```
request → MetricsMiddleware → data/metrics.log → MetricsProcessor → data/kpis.csv
```

`data/metrics.log` holds one JSON object per line:

```json
{"timestamp": "2026-01-01T12:00:00.000+00:00", "method": "GET", "path": "/", "status_code": 200, "latency_ms": 1.65, "client_ip": "127.0.0.1"}
```

## Setup

Requires Python 3.12+. PostgreSQL is only used by `/health-check`; everything else works without it.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then set your database credentials
```

## Usage

Run everything from the project root.

```bash
uvicorn main:app                      # 1. start the API on http://127.0.0.1:8000
python traffic_sim.py                 # 2. in another terminal, send sample requests
python -m src.etl.metricsProcessor    # 3. print the KPIs and write data/kpis.csv
```

| Endpoint | Description |
| --- | --- |
| `GET /` | Liveness check |
| `GET /health-check` | Queries the database: `200` if it answers, `503` if not |
| `GET /api/v1/tasks/` | Sample tasks, with simulated latency |
| `POST /api/v1/tasks/` | Echoes back a task (not stored), with simulated latency |
| `GET /docs` | Interactive API docs |

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests don't need a database.

## Author

Roger Jose Maria

## License

[Apache 2.0](LICENSE)
