from fastapi import FastAPI

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import create_devices_router
from app.services.device_service import DeviceService


repository = InMemoryDeviceRepository()
service = DeviceService(repository)

app = FastAPI(title="NetPulse", description="Simple in-memory device monitoring API")
app.include_router(create_devices_router(service, repository))


@app.get("/health", response_model=dict[str, str])
def health() -> dict[str, str]:
    return {"status": "ok"}