import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def service_and_repository() -> tuple[DeviceService, InMemoryDeviceRepository]:
    repository = InMemoryDeviceRepository()
    return DeviceService(repository), repository


def make_device(device_id: str = "RTR-101", status: str = "online") -> DeviceCreate:
    return DeviceCreate(
        device_id=device_id,
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
        status=status,
    )


def test_register_device(service_and_repository) -> None:
    service, repository = service_and_repository

    registered = service.register(make_device())

    assert registered.device_id == "RTR-101"
    assert service.get("RTR-101") == registered
    assert repository.list_alerts() == []


def test_duplicate_registration_raises_error(service_and_repository) -> None:
    service, _ = service_and_repository
    service.register(make_device())

    with pytest.raises(DeviceAlreadyExistsError):
        service.register(make_device())


def test_missing_device_raises_error(service_and_repository) -> None:
    service, _ = service_and_repository

    with pytest.raises(DeviceNotFoundError):
        service.get("missing")


def test_initial_offline_registration_creates_no_alert(service_and_repository) -> None:
    service, repository = service_and_repository

    service.register(make_device(status="offline"))

    assert repository.list_alerts() == []


def test_online_to_offline_creates_one_alert(service_and_repository) -> None:
    service, repository = service_and_repository
    service.register(make_device())

    updated = service.update_status("RTR-101", "offline")

    assert updated.status == "offline"
    assert len(repository.list_alerts()) == 1
    assert repository.list_alerts()[0].device_id == "RTR-101"


def test_repeated_offline_update_does_not_create_another_alert(
    service_and_repository,
) -> None:
    service, repository = service_and_repository
    service.register(make_device())
    service.update_status("RTR-101", "offline")

    service.update_status("RTR-101", "offline")

    assert len(repository.list_alerts()) == 1