# NetPulse Hands-on 3 / 4

NetPulse now persists devices and alerts in SQLite using SQLAlchemy 2.x. The existing Pydantic API models, DeviceService business rules, repository Protocol, centralized exceptions, summary, and simulated probe remain unchanged.

## Setup and run

```bash
cd netpulse-hands-on-03
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. Run tests with `python -m pytest -q`.

## Swagger walkthrough

1. Register RTR-101 as a router and SW-102 as a switch.
2. GET `/devices/summary`; expect 2 devices, 2 online, 0 offline, and `["router", "switch"]`.
3. PATCH RTR-101 to offline twice. GET `/alerts` returns exactly one alert.
4. GET `/devices/RTR-101/probe` returns `reachable=true` and `simulated=true` without changing status or alerts.
5. Restart Uvicorn and verify GET `/devices` and GET `/alerts` still contain the saved records.

## Persistence and transactions

- `app/db/database.py` owns the SQLite engine and request-scoped session lifecycle.
- `app/db/models.py` declares DeviceRow and AlertRow ORM tables.
- `SQLAlchemyDeviceRepository` implements the existing DeviceRepository Protocol and contains all SQLAlchemy operations.
- The session commits once after successful request completion and rolls back on exceptions.
- An online-to-offline status update and its alert are staged in the same transaction.

## ASGI and Python runtime

Uvicorn is an ASGI server and FastAPI is the ASGI application. ASGI supports asynchronous endpoints such as the simulated probe. SQLite operations in this lab are synchronous; the small-lab trade-off is accepting that short database work inside sync route handlers or async request dependencies, so sync database routes avoid blocking async work where practical. The older WSGI interface is synchronous and does not define ASGI lifespan or native async request handling in the same way.

## CRUD demonstration

Run `python -m examples.sqlite_crud_demo` to create, read, update, and delete a sample row in a temporary SQLite database. It does not delete NetPulse production data.

## Structured logging and request tracing

NetPulse emits application events as one JSON object per line through `structlog` and standard Python logging. Uvicorn access and startup lines remain plain text.

- `request_id` is a safe correlation ID supplied by `X-Request-ID` or generated as a UUID hex value.
- `device_id` identifies the NetPulse device and is different from `request_id`.
- INFO records successful workflow events such as `device_registered`, `device_status_changed`, and `offline_alert_created`.
- WARNING records handled 404/409 outcomes such as `device_not_found` or `device_duplicate`.
- ERROR records unexpected exception types. The logged fields do not include request bodies or raw connection secrets.
- `request_completed` includes the method, path template, status code, and duration in milliseconds.

Example workflow:

```bash
curl -i -X PATCH "http://127.0.0.1:8000/devices/RTR-401/status" \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: lab-trace-401" \
  -d '{"status":"offline"}'
```

The response header and JSON events should contain `lab-trace-401`. Repeating the offline PATCH creates no additional alert.

## Safe logging

Sensitive exact keys `password`, `token`, `api_key`, `authorization`, and `secret` are masked as `***`, with case-insensitive matching. Redaction is a last-resort safety net only. Do not log request bodies, personal data, credentials, authorization headers, or nested sensitive structures. Tests use only a fake `DEMO-DO-NOT-USE` token.

## Hands-on 5 dashboard

The existing FastAPI `GET /devices` endpoint now supports optional `status`, `device_type`, `search`, `limit`, and `offset` parameters. Results are sorted by `device_id`; `limit=0`, `limit=101`, and negative offsets return 422.

Run the idempotent demo seed twice:

```bash
python scripts/seed_devices.py
python scripts/seed_devices.py
```

The first run inserts missing devices and the second skips existing name/IP matches. The script never deletes or overwrites unrelated records.

Start the React dashboard:

```bash
cd frontend
npm install
npm run build
npm run dev
```

Open `http://localhost:5173`. Vite proxies `/devices` and health/alert paths to FastAPI at `http://127.0.0.1:8000`. The dashboard fetches live records, calculates the three status counts, and renders the ID, name, type, IP address, and status table. It includes loading, empty, and error states and no hardcoded device data.

## Hands-on 7 SQLite analytics

`GET /analytics/devices` provides read-only device health and alert insight. It uses SQLAlchemy for counts, grouped device type/status totals, left and inner joins, HAVING repeated-alert detection, latest-alert subqueries, and deterministic ordering.

The current local database schema uses `devices(device_id, name, device_type, ip_address, status)` and `alerts(id, device_id, message, timestamp)`. Alert rows associate with devices by `alerts.device_id = devices.device_id`; no ORM relationship or foreign key migration was added.

Query-plan inspection showed small-table scans and SQLite automatic indexes are sufficient. Device grouping and latest-alert grouping use temporary B-trees; an index was not added because this learner database is small and no persistent migration is needed.

Seed the demo alerts once, then rerun to verify idempotency:

```bash
python scripts/seed_demo_alerts.py
python scripts/seed_demo_alerts.py
```

The seed uses only clearly marked `H7-DEMO` messages and existing devices. Cleanup is limited to those demo messages:

```bash
python scripts/seed_demo_alerts.py --cleanup
```

Before the first seed, create a timestamped backup. The live backup is ignored by Git. Restore it only if the database needs to be rolled back to its pre-demo state.

The React dashboard reads `/analytics/devices` for grouped device bars, total/repeated alert cards, repeated-alert rows, and latest-alert cards. Registration refreshes analytics and inventory together.

## Hands-on 6 device management

The dashboard provides registration and server-side search/filter controls.

- `POST /devices` requires `device_id`, `name`, `device_type`, and `ip_address`; `status` defaults to `online` and accepts `online` or `offline`.
- Duplicate IDs return HTTP 409; invalid fields return 422; missing devices return 404.
- Search is sent to `GET /devices?search=...` and name/IP/device ID text are supported by the existing backend behavior.
- Status and device type filters are combined as query parameters such as `GET /devices?status=online&device_type=router`.
- Summary cards always use full inventory counts, while the table shows filtered matches only.
- Clear Filters returns the full inventory. Pagination UI and status editing are not included.

The React Add Device form is available from the dashboard header and refreshes full and filtered inventory after a successful registration.

## In-memory versus persistence

Devices and alerts persist in `netpulse.db` across Uvicorn restarts. The file is intentionally ignored by Git. Tests use separate temporary SQLite files and never modify the live database.