import structlog

from app.events import create_offline_alert
from app.models import DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary
from app.repositories.contracts import DeviceRepository


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository

    def register(self, device: DeviceCreate) -> DeviceResponse:
        if self.repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        registered = self.repository.add_device(device)
        structlog.get_logger("netpulse.service").info(
            "device_registered",
            device_id=registered.device_id,
        )
        return registered

    def list(self) -> list[DeviceResponse]:
        return self.repository.list_devices()

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def get(self, device_id: str) -> DeviceResponse:
        return self.get_device(device_id)

    def get_device_summary(self) -> DeviceSummary:
        devices = self.repository.list_devices()
        online_count = sum(device.status == "online" for device in devices)
        offline_count = sum(device.status == "offline" for device in devices)
        device_types = sorted({device.device_type for device in devices})

        return DeviceSummary(
            total_devices=len(devices),
            online_count=online_count,
            offline_count=offline_count,
            device_types=device_types,
        )

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        device = self.repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)

        updated_device = self.repository.update_status(device_id, status)
        if updated_device is None:
            raise DeviceNotFoundError(device_id)

        if device.status != updated_device.status:
            structlog.get_logger("netpulse.service").info(
                "device_status_changed",
                device_id=device_id,
                previous_status=device.status,
                status=updated_device.status,
            )

        if device.status == "online" and updated_device.status == "offline":
            create_offline_alert(self.repository, device_id)

        return updated_device