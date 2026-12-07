import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.db.database import engine
from app.db.models import Base
from app.routes.analytics import router as analytics_router
from app.routes.devices import create_devices_router
from app.logging_config import configure_logging
from app.middleware.request_id import RequestIDMiddleware
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
)

configure_logging()


# Importing db.models registers both ORM tables before create_all.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="NetPulse", description="Persistent SQLite device monitoring API")
app.add_middleware(RequestIDMiddleware)
app.include_router(create_devices_router())
app.include_router(analytics_router)


@app.exception_handler(DeviceAlreadyExistsError)
async def handle_device_already_exists(
    request: Request, error: DeviceAlreadyExistsError
) -> JSONResponse:
    device_id = error.args[0] if error.args else None
    structlog.get_logger("netpulse.api").warning(
        "device_duplicate",
        level="warning",
        error_type="DeviceAlreadyExistsError",
        device_id=device_id,
    )
    return JSONResponse(status_code=409, content={"detail": f"Device {device_id} already exists"})


@app.exception_handler(DeviceNotFoundError)
async def handle_device_not_found(
    request: Request, error: DeviceNotFoundError
) -> JSONResponse:
    device_id = error.args[0] if error.args else None
    structlog.get_logger("netpulse.api").warning(
        "device_not_found",
        level="warning",
        error_type="DeviceNotFoundError",
        device_id=device_id,
    )
    return JSONResponse(status_code=404, content={"detail": f"Device {device_id} not found"})


@app.get("/health", response_model=dict[str, str])
def health() -> dict[str, str]:
    return {"status": "ok"}