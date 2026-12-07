from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus
from app.repositories.contracts import DeviceRepository


class InMemoryDeviceRepository(DeviceRepository):
    def __init__(self) -> None:
        self._devices: dict[str, DeviceResponse] = {}
        self._alerts: list[AlertResponse] = []

    def add_device(self, device: DeviceCreate | DeviceResponse) -> DeviceResponse:
        stored_device = DeviceResponse.model_validate(device.model_dump())
        self._devices[stored_device.device_id] = stored_device
        return stored_device.model_copy()

    def list_devices(self) -> list[DeviceResponse]:
        return [device.model_copy() for device in self._devices.values()]

    def get_device(self, device_id: str) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        return device.model_copy() if device is not None else None

    def update_status(
        self, device_id: str, status: DeviceStatus
    ) -> DeviceResponse | None:
        device = self._devices.get(device_id)
        if device is None:
            return None

        updated_device = device.model_copy(update={"status": status})
        self._devices[device_id] = updated_device
        return updated_device.model_copy()

    def save_alert(self, alert: AlertResponse) -> AlertResponse:
        saved_alert = alert.model_copy()
        self._alerts.append(saved_alert)
        return saved_alert.model_copy()

    def list_alerts(self) -> list[AlertResponse]:
        return [alert.model_copy() for alert in self._alerts]