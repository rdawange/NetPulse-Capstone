from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow
from app.models import (
    DeviceAlertCount,
    DeviceAnalytics,
    DeviceTypeStatusCount,
    LatestAlert,
)


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get_device_analytics(self) -> DeviceAnalytics:
        total_devices = self.session.scalar(select(func.count()).select_from(DeviceRow)) or 0
        online_devices = self.session.scalar(
            select(func.count()).select_from(DeviceRow).where(DeviceRow.status == "online")
        ) or 0
        offline_devices = self.session.scalar(
            select(func.count()).select_from(DeviceRow).where(DeviceRow.status == "offline")
        ) or 0

        grouped_rows = self.session.execute(
            select(DeviceRow.device_type, DeviceRow.status, func.count())
            .where((DeviceRow.status == "online") | (DeviceRow.status == "offline"))
            .group_by(DeviceRow.device_type, DeviceRow.status)
            .order_by(DeviceRow.device_type, DeviceRow.status)
        ).all()
        devices_by_type_status = [
            DeviceTypeStatusCount(device_type=row[0], status=row[1], count=row[2])
            for row in grouped_rows
        ]

        total_alerts = self.session.scalar(select(func.count()).select_from(AlertRow)) or 0

        per_device_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id),
            )
            .outerjoin(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(DeviceRow.device_id)
        ).all()
        alerts_per_device = [
            DeviceAlertCount(device_id=row[0], name=row[1], alert_count=row[2])
            for row in per_device_rows
        ]

        repeated_rows = self.session.execute(
            select(
                DeviceRow.device_id,
                DeviceRow.name,
                func.count(AlertRow.id),
            )
            .join(AlertRow, AlertRow.device_id == DeviceRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        repeated_alert_devices = [
            DeviceAlertCount(device_id=row[0], name=row[1], alert_count=row[2])
            for row in repeated_rows
        ]

        latest_timestamp_subquery = (
            select(
                AlertRow.device_id,
                func.max(AlertRow.timestamp).label("latest_timestamp"),
            )
            .group_by(AlertRow.device_id)
            .subquery()
        )
        latest_alert_rows = self.session.execute(
            select(
                AlertRow.id,
                AlertRow.device_id,
                DeviceRow.name,
                AlertRow.message,
                AlertRow.timestamp,
            )
            .join(
                latest_timestamp_subquery,
                (latest_timestamp_subquery.c.device_id == AlertRow.device_id)
                & (latest_timestamp_subquery.c.latest_timestamp == AlertRow.timestamp),
            )
            .join(DeviceRow, DeviceRow.device_id == AlertRow.device_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
            .limit(5)
        ).all()
        latest_alerts = [
            LatestAlert(
                id=row[0],
                device_id=row[1],
                name=row[2],
                message=row[3],
                timestamp=row[4],
            )
            for row in latest_alert_rows
        ]

        return DeviceAnalytics(
            total_devices=total_devices,
            online_devices=online_devices,
            offline_devices=offline_devices,
            devices_by_type_status=devices_by_type_status,
            total_alerts=total_alerts,
            alerts_per_device=alerts_per_device,
            repeated_alert_devices=repeated_alert_devices,
            repeated_alert_device_count=len(repeated_alert_devices),
            latest_alerts=latest_alerts,
        )
