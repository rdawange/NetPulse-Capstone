from datetime import datetime, timezone

import structlog

from app.models import AlertResponse
from app.repositories.contracts import DeviceRepository


def create_offline_alert(
    repository: DeviceRepository, device_id: str
) -> AlertResponse:
    alert = AlertResponse(
        device_id=device_id,
        message=f"Device {device_id} changed from online to offline.",
        timestamp=datetime.now(timezone.utc),
    )
    saved_alert = repository.save_alert(alert)
    structlog.get_logger("netpulse.alert").info(
        "offline_alert_created",
        device_id=device_id,
    )
    return saved_alert