import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.models import Base
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def sqlite_session(tmp_path):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)
    session = session_factory()
    yield session, session_factory
    session.close()
    engine.dispose()


def make_device(device_id: str = "RTR-101", status: str = "online") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status=status,
    )


def test_create_read_update_summary_and_duplicate(sqlite_session) -> None:
    session, _ = sqlite_session
    repository = SQLAlchemyDeviceRepository(session)
    service = DeviceService(repository)

    service.register(make_device())
    session.commit()

    assert service.get("RTR-101").status == "online"
    assert service.get_device_summary().total_devices == 1

    updated = service.update_status("RTR-101", "offline")
    session.commit()

    assert updated.status == "offline"
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_and_offline_alert_rules(sqlite_session) -> None:
    session, _ = sqlite_session
    repository = SQLAlchemyDeviceRepository(session)
    service = DeviceService(repository)

    with pytest.raises(DeviceNotFoundError):
        service.get("missing")

    service.register(make_device())
    service.update_status("RTR-101", "offline")
    service.update_status("RTR-101", "offline")
    session.commit()

    assert len(repository.list_alerts()) == 1


def test_persistence_across_separate_sessions(sqlite_session) -> None:
    _, session_factory = sqlite_session

    with session_factory() as first:
        first_repository = SQLAlchemyDeviceRepository(first)
        DeviceService(first_repository).register(make_device())
        first.commit()

    with session_factory() as second:
        second_repository = SQLAlchemyDeviceRepository(second)
        assert second_repository.get_device("RTR-101") is not None


def test_rollback_reverts_status_and_alert(sqlite_session) -> None:
    _, session_factory = sqlite_session

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        service.register(make_device())
        session.commit()

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        service = DeviceService(repository)
        service.update_status("RTR-101", "offline")
        alert = repository.save_alert
        from app.models import AlertResponse
        from datetime import datetime, timezone

        alert(AlertResponse(
            device_id="RTR-101",
            message="Device RTR-101 changed from online to offline.",
            timestamp=datetime.now(timezone.utc),
        ))
        session.rollback()

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        assert repository.get_device("RTR-101").status == "online"
        assert repository.list_alerts() == []
