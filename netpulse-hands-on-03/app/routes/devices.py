import structlog
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository

from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    ProbeResponse,
    StatusUpdate,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


def get_repository(
    session: Session = Depends(get_session, scope="function"),
) -> SQLAlchemyDeviceRepository:
    return SQLAlchemyDeviceRepository(session)


def get_service(
    repository: SQLAlchemyDeviceRepository = Depends(get_repository),
) -> DeviceService:
    return DeviceService(repository)


def create_devices_router() -> APIRouter:
    router = APIRouter()

    @router.post(
        "/devices",
        response_model=DeviceResponse,
        status_code=status.HTTP_201_CREATED,
        responses={409: {"description": "A device with this ID already exists."}},
    )
    def register_device(
        device: DeviceCreate,
        service: DeviceService = Depends(get_service),
    ) -> DeviceResponse:
        structlog.get_logger("netpulse.route").info(
            "device_registration_requested",
            device_id=device.device_id,
        )
        return service.register(device)

    @router.get("/devices", response_model=list[DeviceResponse])
    def list_devices(
        status: str | None = Query(default=None),
        device_type: str | None = Query(default=None),
        search: str | None = Query(default=None),
        limit: int | None = Query(default=None, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        service: DeviceService = Depends(get_service),
    ) -> list[DeviceResponse]:
        return service.list(status, device_type, search, limit, offset)

    @router.get("/devices/summary", response_model=DeviceSummary)
    def get_device_summary(
        service: DeviceService = Depends(get_service),
    ) -> DeviceSummary:
        return service.get_device_summary()

    @router.get(
        "/devices/{device_id}/probe",
        response_model=ProbeResponse,
        responses={404: {"description": "Device not found."}},
    )
    async def probe_device(
        device_id: str,
        service: DeviceService = Depends(get_service),
    ) -> dict[str, object]:
        service.get_device(device_id)
        return await simulate_device_probe(device_id)

    @router.get(
        "/devices/{device_id}",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found."}},
    )
    def get_device(
        device_id: str,
        service: DeviceService = Depends(get_service),
    ) -> DeviceResponse:
        return service.get_device(device_id)

    @router.patch(
        "/devices/{device_id}/status",
        response_model=DeviceResponse,
        responses={404: {"description": "Device not found."}},
    )
    def update_device_status(
        device_id: str,
        update: StatusUpdate,
        service: DeviceService = Depends(get_service),
    ) -> DeviceResponse:
        return service.update_status(device_id, update.status)

    @router.get("/alerts", response_model=list[AlertResponse])
    def list_alerts(
        repository: SQLAlchemyDeviceRepository = Depends(get_repository),
    ) -> list[AlertResponse]:
        return repository.list_alerts()

    return router