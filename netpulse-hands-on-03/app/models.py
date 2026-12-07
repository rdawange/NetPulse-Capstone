from datetime import datetime
from typing import Literal
from ipaddress import IPv4Address

from pydantic import BaseModel, ConfigDict, Field, field_validator


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    device_id: str = Field(min_length=1, examples=["RTR-101"])
    name: str = Field(min_length=1, examples=["Branch Router"])
    device_type: DeviceType = Field(examples=["router"])
    ip_address: str = Field(examples=["192.168.10.1"])
    status: DeviceStatus = Field(default="online", examples=["online"])

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, value: str) -> str:
        try:
            return str(IPv4Address(value))
        except ValueError as error:
            raise ValueError("ip_address must be a valid IPv4 address") from error


class DeviceResponse(BaseModel):
    device_id: str
    name: str
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus

    @field_validator("ip_address")
    @classmethod
    def validate_ipv4(cls, value: str) -> str:
        try:
            return str(IPv4Address(value))
        except ValueError as error:
            raise ValueError("ip_address must be a valid IPv4 address") from error


class StatusUpdate(BaseModel):
    status: DeviceStatus = Field(examples=["offline"])


class AlertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    device_id: str
    message: str
    timestamp: datetime


class DeviceSummary(BaseModel):
    total_devices: int
    online_count: int
    offline_count: int
    device_types: list[DeviceType]


class ProbeResponse(BaseModel):
    device_id: str
    reachable: bool
    simulated: bool


class DeviceTypeStatusCount(BaseModel):
    device_type: str
    status: DeviceStatus
    count: int


class DeviceAlertCount(BaseModel):
    device_id: str
    name: str
    alert_count: int


class LatestAlert(BaseModel):
    id: int
    device_id: str
    name: str
    message: str
    timestamp: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    devices_by_type_status: list[DeviceTypeStatusCount]
    total_alerts: int
    alerts_per_device: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    repeated_alert_device_count: int
    latest_alerts: list[LatestAlert]