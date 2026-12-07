# NetPulse Hands-on 3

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

## In-memory versus persistence

Devices and alerts persist in `netpulse.db` across Uvicorn restarts. The file is intentionally ignored by Git. Tests use separate temporary SQLite files and never modify the live database.