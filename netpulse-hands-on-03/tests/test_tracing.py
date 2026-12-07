import json
import logging
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import get_session
from app.db.models import Base
from app.logging_config import redact_sensitive_fields
from app.main import app


@pytest.fixture
def tracing_client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'tracing.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_get_session():
        session = session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def json_lines(output: str) -> list[dict]:
    events = []
    for line in output.splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def test_generated_supplied_and_invalid_request_ids(tracing_client, caplog) -> None:
    caplog.set_level(logging.INFO)
    generated = tracing_client.get("/health")
    supplied = tracing_client.get(
        "/health",
        headers={"X-Request-ID": "lab-trace-101"},
    )
    invalid = tracing_client.get(
        "/health",
        headers={"X-Request-ID": "bad header value"},
    )

    assert generated.headers["X-Request-ID"]
    assert supplied.headers["X-Request-ID"] == "lab-trace-101"
    assert re.fullmatch(r"[A-Za-z0-9_-]{1,64}", invalid.headers["X-Request-ID"])

    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.getMessage().startswith("{")
    ]
    request_events = [event for event in events if event.get("event") == "request_completed"]
    assert len(request_events) == 3
    assert any(event.get("request_id") == "lab-trace-101" for event in request_events)


def test_request_workflow_alert_and_domain_errors(tracing_client, caplog) -> None:
    caplog.set_level(logging.INFO)
    device = {
        "device_id": "RTR-501",
        "name": "Trace Router",
        "device_type": "router",
        "ip_address": "192.168.10.51",
        "status": "online",
    }

    registered = tracing_client.post("/devices", json=device)
    assert registered.status_code == 201

    patched = tracing_client.patch(
        "/devices/RTR-501/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-401"},
    )
    repeated = tracing_client.patch(
        "/devices/RTR-501/status",
        json={"status": "offline"},
        headers={"X-Request-ID": "lab-trace-401"},
    )

    assert patched.status_code == 200
    assert repeated.status_code == 200
    alerts = tracing_client.get("/alerts").json()
    assert len([alert for alert in alerts if alert["device_id"] == "RTR-501"]) == 1

    missing = tracing_client.get(
        "/devices/MISSING",
        headers={"X-Request-ID": "lab-trace-404"},
    )
    duplicate = tracing_client.post("/devices", json=device)

    assert missing.status_code == 404
    assert missing.headers["X-Request-ID"] == "lab-trace-404"
    assert duplicate.status_code == 409

    events = [
        json.loads(record.getMessage())
        for record in caplog.records
        if record.getMessage().startswith("{")
    ]
    trace_events = [event for event in events if event.get("request_id") == "lab-trace-401"]
    names = {event.get("event") for event in trace_events}
    assert "device_status_changed" in names
    assert "offline_alert_created" in names
    assert "request_completed" in names


def test_redaction_masks_fake_token_and_preserves_device_id() -> None:
    event = redact_sensitive_fields(
        None,
        "info",
        {
            "event": "redaction_test",
            "device_id": "RTR-TEST",
            "token": "DEMO-DO-NOT-USE",
        },
    )

    rendered = json.dumps(event)
    assert event["token"] == "***"
    assert event["device_id"] == "RTR-TEST"
    assert "DEMO-DO-NOT-USE" not in rendered
