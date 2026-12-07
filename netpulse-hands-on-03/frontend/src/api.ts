export interface Device {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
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
