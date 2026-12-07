from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, DeviceRow
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository


def run_demo() -> None:
    database_path = Path("examples/crud_demo.db")
    database_path.unlink(missing_ok=True)
    engine = create_engine(
        f"sqlite:///{database_path}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        device = repository.add_device(DeviceCreate(
            device_id="DEV-301",
            name="Sample Device",
            device_type="server",
            ip_address="10.0.0.30",
            status="online",
        ))
        session.commit()
        print("Create:", device.model_dump())

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        print("Read:", repository.get_device("DEV-301").model_dump())
        print("Update:", repository.update_status("DEV-301", "offline").model_dump())
        session.commit()

    with session_factory() as session:
        repository = SQLAlchemyDeviceRepository(session)
        row = session.get(DeviceRow, "DEV-301")
        session.delete(row)
        session.commit()
        print("Delete: device DEV-301 removed")

    engine.dispose()
    database_path.unlink(missing_ok=True)


if __name__ == "__main__":
    run_demo()
