# NetPulse

A small modular-monolith device monitoring API. It uses in-memory Python collections and does not ping devices or persist data; restarting the process clears devices and alerts.

## Run

Install dependencies in your selected Python environment, then from the project root run:

```bash
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the six endpoints. Run the service tests with `python -m pytest -q`.

## Architecture

- Routes validate and expose the HTTP contract, translating service errors to HTTP 404 and 409 responses.
- The service applies device registration, lookup, and status-transition rules without HTTP concerns.
- The repository owns the in-memory device dictionary and alert list, returning copies to callers.
- The event function creates and stores an alert through the repository when a device first transitions from online to offline.

These modules run together as one deployable modular monolith. A future database-backed repository can implement the same repository operations while leaving the service's business rules unchanged.