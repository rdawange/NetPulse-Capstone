# NetPulse Hands-on 2

A modular-monolith device monitoring API that uses Python OOP, collections, domain exceptions, and a simulated asynchronous probe. This lab remains in-memory: it does not ping real devices or persist data. Restarting the process clears all devices and alerts.

## Setup and run

From this folder, create and activate a virtual environment if needed:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs`. The OpenAPI contract is available at `/openapi.json`. Run tests with:

```bash
python -m pytest -q
```

Run the sequential versus concurrent async demonstration from the project root:

```bash
python -m examples.async_probe_demo
```

## Swagger walkthrough

1. Register `RTR-101` and `SW-102` as shown in the Hands-on 2 instructions.
2. GET `/devices/summary`: expect `total_devices=2`, `online_count=2`, `offline_count=0`, and `device_types=["router", "switch"]`.
3. PATCH `RTR-101` to `offline`, then repeat it. GET `/alerts` returns exactly one alert.
4. GET `/devices/RTR-101/probe`: it returns a simulated result without changing status or alerts.
5. Duplicate registration returns 409, an unknown device returns 404, and invalid Pydantic input returns 422.

## Architecture

- `DeviceRepository` defines a typed Protocol derived from the in-memory repository operations.
- `InMemoryDeviceRepository` implements the Protocol with instance-level dictionaries and lists, returning copies to prevent accidental mutation.
- `DeviceService` depends on the protocol, contains domain rules, and uses a list, dictionary counts, and a set for the device summary.
- `app/main.py` centrally maps `DeviceAlreadyExistsError` to 409 and `DeviceNotFoundError` to 404.
- `simulate_device_probe` demonstrates `asyncio.sleep` only; it performs no real network or storage operation.

The repository contract can later be implemented by database-backed storage without changing service business rules. FastAPI routes remain the HTTP and validation layer. Repeated online-to-offline transitions create no duplicate alerts.

## In-memory reset

All devices and alerts reset when the Uvicorn process restarts or stops. This is intentional for Hands-on 2 and will be replaced only in a later hands-on.