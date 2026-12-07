from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import get_session
from app.db.models import AlertRow, Base, DeviceRow
from app.main import app
from app.repositories.analytics_repository import AnalyticsRepository


@pytest.fixture
def analytics_session(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'analytics.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    with session_factory() as session:
        yield session, session_factory

    engine.dispose()


def test_grouped_totals_and_left_join_empty_alerts(analytics_session) -> None:
    session, _ = analytics_session
    session.add_all([
        DeviceRow(device_id="RTR-1", name="Router 1", device_type="router", ip_address="10.0.0.1", status="online"),
        DeviceRow(device_id="SW-1", name="Switch 1", device_type="switch", ip_address="10.0.0.2", status="offline"),
    ])
    session.commit()

    result = AnalyticsRepository(session).get_device_analytics()

    assert result.total_devices == 2
    assert result.online_devices == 1
    assert result.offline_devices == 1
    assert result.total_alerts == 0
    assert {row.device_id: row.alert_count for row in result.alerts_per_device} == {
        "RTR-1": 0,
        "SW-1": 0,
    }


def test_repeated_alert_having_join_and_latest_alert(analytics_session) -> None:
    session, _ = analytics_session
    session.add_all([
        DeviceRow(device_id="RTR-103", name="Repeat Router", device_type="router", ip_address="10.0.0.103", status="offline"),
        DeviceRow(device_id="SW-103", name="Quiet Switch", device_type="switch", ip_address="10.0.0.104", status="online"),
    ])
    now = datetime.now(timezone.utc)
    session.add_all([
        AlertRow(device_id="RTR-103", message="DEMO alert one", timestamp=now - timedelta(minutes=2)),
        AlertRow(device_id="RTR-103", message="DEMO alert two", timestamp=now),
        AlertRow(device_id="SW-103", message="One alert", timestamp=now - timedelta(minutes=1)),
    ])
    session.commit()

    result = AnalyticsRepository(session).get_device_analytics()

    assert result.total_alerts == 3
    assert result.repeated_alert_device_count == 1
    assert result.repeated_alert_devices[0].device_id == "RTR-103"
    assert result.repeated_alert_devices[0].alert_count == 2
    assert result.latest_alerts[0].device_id == "RTR-103"


def test_empty_database_analytics(analytics_session) -> None:
    session, _ = analytics_session

    result = AnalyticsRepository(session).get_device_analytics()

    assert result.total_devices == 0
    assert result.online_devices == 0
    assert result.offline_devices == 0
    assert result.devices_by_type_status == []
    assert result.total_alerts == 0
    assert result.alerts_per_device == []
    assert result.repeated_alert_devices == []
    assert result.latest_alerts == []


def test_demo_alert_seed_is_idempotent(analytics_session) -> None:
    session, _ = analytics_session
    session.add_all([
        DeviceRow(device_id="RTR-106", name="Chennai Edge", device_type="router", ip_address="192.168.80.10", status="online"),
        DeviceRow(device_id="RTR-DEMO-01", name="Core Router", device_type="router", ip_address="192.168.60.11", status="online"),
        DeviceRow(device_id="RTR-DEMO-02", name="Branch Router", device_type="router", ip_address="192.168.60.12", status="offline"),
    ])
    session.commit()

    from scripts.seed_demo_alerts import seed

    first = seed(session)
    second = seed(session)

    assert first == (4, 0)
    assert second == (0, 4)
    analytics = AnalyticsRepository(session).get_device_analytics()
    assert analytics.total_alerts == 4
    assert analytics.repeated_alert_device_count == 1


def test_analytics_endpoint_uses_temporary_database(tmp_path) -> None:
    engine = create_engine(
        f"sqlite:///{tmp_path / 'endpoint.db'}",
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
    try:
        with TestClient(app) as client:
            response = client.get("/analytics/devices")
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

    assert response.status_code == 200
    assert response.json()["total_devices"] == 0
    assert response.json()["total_alerts"] == 0
