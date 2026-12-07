import argparse
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, ".")

from app.db.database import SessionLocal
from app.db.models import AlertRow, DeviceRow


DEMO_PREFIX = "H7-DEMO"


def get_demo_alerts() -> list[tuple[str, str, datetime]]:
    now = datetime.now(timezone.utc).replace(microsecond=0)
    return [
        ("RTR-106", f"{DEMO_PREFIX}: Chennai edge router connectivity alert", now - timedelta(minutes=30)),
        ("RTR-106", f"{DEMO_PREFIX}: Chennai edge router latency alert", now - timedelta(minutes=10)),
        ("RTR-DEMO-01", f"{DEMO_PREFIX}: Core router maintenance alert", now - timedelta(minutes=20)),
        ("RTR-DEMO-02", f"{DEMO_PREFIX}: Branch router offline alert", now - timedelta(minutes=5)),
    ]


def seed(session) -> tuple[int, int]:
    inserted = 0
    skipped = 0

    for device_id, message, timestamp in get_demo_alerts():
        device = session.get(DeviceRow, device_id)
        if device is None:
            skipped += 1
            continue

        existing = session.query(AlertRow).filter(
            AlertRow.device_id == device_id,
            AlertRow.message == message,
        ).first()
        if existing is not None:
            skipped += 1
            continue

        session.add(AlertRow(device_id=device_id, message=message, timestamp=timestamp))
        inserted += 1

    session.commit()
    return inserted, skipped


def cleanup(session) -> int:
    removed = session.query(AlertRow).filter(AlertRow.message.like(f"{DEMO_PREFIX}%")).delete()
    session.commit()
    return removed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cleanup", action="store_true")
    args = parser.parse_args()

    with SessionLocal() as session:
        if args.cleanup:
            print(f"Removed demo alerts: {cleanup(session)}")
        else:
            inserted, skipped = seed(session)
            print(f"Inserted demo alerts: {inserted}")
            print(f"Skipped existing/missing devices: {skipped}")


if __name__ == "__main__":
    main()
