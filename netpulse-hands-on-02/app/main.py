from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.repositories.device_repository import InMemoryDeviceRepository
from app.routes.devices import create_devices_router
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


repository = InMemoryDeviceRepository()
service = DeviceService(repository)

app = FastAPI(title="NetPulse", description="Simple in-memory device monitoring API")
app.include_router(create_devices_router(service, repository))


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_device_already_exists(
    request: Request, error: DeviceAlreadyExistsError
) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": f"Device {error.args[0]} already exists"})


@app.exception_handler(DeviceNotFoundError)
async def handle_device_not_found(
    request: Request, error: DeviceNotFoundError
) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": f"Device {error.args[0]} not found"})


@app.get("/health", response_model=dict[str, str])
def health() -> dict[str, str]:
    return {"status": "ok"}