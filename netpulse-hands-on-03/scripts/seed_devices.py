import sys

sys.path.insert(0, ".")

from app.db.database import SessionLocal
from app.db.models import DeviceRow


DEMO_DEVICES = [
    ("RTR-DEMO-01", "Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("RTR-DEMO-02", "Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("RTR-DEMO-03", "Office-Router-03", "router", "192.168.60.13", "online"),
    ("RTR-DEMO-04", "Edge-Router-04", "router", "192.168.60.14", "online"),
    ("RTR-DEMO-05", "Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("SW-DEMO-01", "Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("SW-DEMO-02", "Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("SW-DEMO-03", "Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("SW-DEMO-04", "Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("SW-DEMO-05", "Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("SRV-DEMO-01", "App-Server-01", "server", "172.16.60.31", "online"),
    ("SRV-DEMO-02", "Database-Server-02", "server", "172.16.60.32", "online"),
    ("SRV-DEMO-03", "Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("SRV-DEMO-04", "File-Server-04", "server", "172.16.60.34", "online"),
    ("SRV-DEMO-05", "Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def main() -> None:
    inserted = 0
    skipped = 0

    with SessionLocal() as session:
        for device_id, name, device_type, ip_address, status in DEMO_DEVICES:
            existing = session.query(DeviceRow).filter(
                (DeviceRow.name == name) | (DeviceRow.ip_address == ip_address)
            ).first()
            if existing is not None:
                skipped += 1
                continue

            session.add(DeviceRow(
                device_id=device_id,
                name=name,
                device_type=device_type,
                ip_address=ip_address,
                status=status,
            ))
            inserted += 1

        session.commit()

    print(f"Inserted: {inserted}")
    print(f"Skipped: {skipped}")


if __name__ == "__main__":
    main()
