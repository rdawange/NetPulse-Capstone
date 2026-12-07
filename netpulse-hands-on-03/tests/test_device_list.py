import pytest
from fastapi.testclient import TestClient

from app.db.database import get_session
from app.db.models import Base
from app.main import app
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


@pytest.fixture
def list_client(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'list.db'}",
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
        client.post("/devices", json={
            "device_id": "ZZ-003",
            "name": "Cisco Router",
            "device_type": "router",
            "ip_address": "192.168.60.3",
            "status": "online",
        })
        client.post("/devices", json={
            "device_id": "AA-001",
            "name": "Office Switch",
            "device_type": "switch",
            "ip_address": "10.20.60.1",
            "status": "offline",
        })
        client.post("/devices", json={
            "device_id": "BB-002",
            "name": "App Server",
            "device_type": "server",
            "ip_address": "172.16.60.2",
            "status": "online",
        })
        yield client
    app.dependency_overrides.clear()
    engine.dispose()


def test_filtered_sorted_and_paginated_list(list_client) -> None:
    filtered = list_client.get("/devices", params={"status": "offline"})
    typed = list_client.get("/devices", params={"device_type": "router"})
    searched = list_client.get("/devices", params={"search": "Cisco"})
    paged = list_client.get("/devices", params={"limit": 2, "offset": 1})

    assert filtered.status_code == 200
    assert [row["device_id"] for row in filtered.json()] == ["AA-001"]
    assert [row["device_id"] for row in typed.json()] == ["ZZ-003"]
    assert [row["device_id"] for row in searched.json()] == ["ZZ-003"]
    assert [row["device_id"] for row in paged.json()] == ["BB-002", "ZZ-003"]


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_invalid_pagination_returns_422(list_client, query) -> None:
    response = list_client.get(f"/devices?{query}")
    assert response.status_code == 422


def test_register_and_duplicate_return_expected_statuses(list_client) -> None:
    device = {
        "device_id": "RTR-106",
        "name": "Chennai-Edge-Router",
        "device_type": "router",
        "ip_address": "192.168.80.10",
        "status": "online",
    }

    created = list_client.post("/devices", json=device)
    duplicate = list_client.post("/devices", json=device)

    assert created.status_code == 201
    assert created.json()["device_id"] == "RTR-106"
    assert duplicate.status_code == 409
    assert "already exists" in duplicate.json()["detail"]
