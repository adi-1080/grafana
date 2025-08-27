# FastAPI + Prometheus + Grafana + Loki + Tempo (MVP)

A minimal, batteries-included observability demo:

- **FastAPI** dummy service with a single `/hello` endpoint
- **Prometheus** scrapes `/metrics` (request count & latency histograms)
- **Loki + Promtail** collect **logs** from the service
- **Tempo** collects **traces** via OTLP (HTTP)
- **Grafana** shows Metrics, Logs, and Traces (pre-provisioned datasources and a simple dashboard)

## Quick Start

### 1) Prereqs
- Docker + Docker Compose installed

### 2) Start the stack
```bash
docker compose up -d --build
```

Services:
- App: http://localhost:8000 (try `/hello?name=You` and `/metrics`)
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000  (user **admin** / pass **admin**)
- Loki: http://localhost:3100
- Tempo: http://localhost:3200

### 3) Generate traffic
In another terminal:
```bash
python3 load_test/traffic.py --rps 10 --seconds 120
```
(You can also just refresh `/hello` in your browser a few times.)

### 4) View in Grafana
- Sign in → Home → Dashboards → **FastAPI Observability**
- You should see:
  - **Requests in last 5m** (Prometheus)
  - **P95 latency** (Prometheus)
  - **App Logs** (Loki) – includes path, status, duration ms
  - **Recent Traces** (Tempo) – you can also use *Explore → Tempo* to see traces per request

If you don't see data yet, wait ~15s after sending traffic.

### 5) Stopping
```bash
docker compose down
```

## How it works

- The app uses `prometheus-fastapi-instrumentator` to expose `/metrics`.
- OpenTelemetry SDK instruments FastAPI + requests and exports spans via OTLP HTTP to Tempo.
- Logs are written to `/logs/app.log`. Promtail tails that file and pushes to Loki.
- Grafana is pre-provisioned with Prometheus/Loki/Tempo datasources and a simple dashboard.

## Recording tips (3–5 minutes)

1. `docker compose up -d --build`
2. Open `http://localhost:8000` and `http://localhost:8000/metrics`
3. Run `python3 load_test/traffic.py --rps 15 --seconds 60`
4. In Grafana:
   - Open *FastAPI Observability* dashboard
   - Show metrics panels updating
   - Switch to *Explore → Loki* to show logs
   - Switch to *Explore → Tempo* to show a trace (pick any recent trace)
5. Briefly explain each component and how they connect.

## Troubleshooting

- **No metrics?** Make sure Prometheus can reach `app:8000/metrics`. Check `prometheus` targets UI.
- **No logs?** Ensure the `logs/` folder exists and the app is writing to `/logs/app.log`. Promtail must see `/logs/*.log`.
- **No traces?** Confirm the app environment `OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo:4318` and check Tempo at `:3200`.
- **Ports in use?** Change the published ports in `docker-compose.yml` if anything conflicts.
