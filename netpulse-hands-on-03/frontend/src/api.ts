export interface Device {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

export interface DeviceTypeStatusCount {
  device_type: string
  status: 'online' | 'offline'
  count: number
}

export interface DeviceAlertCount {
  device_id: string
  name: string
  alert_count: number
}

export interface LatestAlert {
  id: number
  device_id: string
  name: string
  message: string
  timestamp: string
}

export interface DeviceAnalytics {
  total_devices: number
  online_devices: number
  offline_devices: number
  devices_by_type_status: DeviceTypeStatusCount[]
  total_alerts: number
  alerts_per_device: DeviceAlertCount[]
  repeated_alert_devices: DeviceAlertCount[]
  repeated_alert_device_count: number
  latest_alerts: LatestAlert[]
}

export interface DeviceCreate {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

export async function getDevices(params?: {
  search?: string
  status?: string
  device_type?: string
}) {
  const query = new URLSearchParams()
  if (params?.search) query.set('search', params.search)
  if (params?.status) query.set('status', params.status)
  if (params?.device_type) query.set('device_type', params.device_type)

  const suffix = query.size > 0 ? `?${query.toString()}` : ''
  const response = await fetch(`/devices${suffix}`)
  if (!response.ok) {
    throw new Error(`Unable to load devices (HTTP ${response.status})`)
  }
  return (await response.json()) as Device[]
}

export async function getAnalytics() {
  const response = await fetch('/analytics/devices')
  if (!response.ok) {
    throw new Error(`Unable to load analytics (HTTP ${response.status})`)
  }
  return (await response.json()) as DeviceAnalytics
}

export async function createDevice(device: DeviceCreate) {
  const response = await fetch('/devices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(device),
  })

  if (!response.ok) {
    const body = await response.json().catch(() => null)
    const detail = body && typeof body.detail === 'string'
      ? body.detail
      : 'Device could not be registered'
    throw new Error(detail)
  }

  return (await response.json()) as Device
}
