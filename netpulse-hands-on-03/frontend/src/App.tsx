import { useEffect, useState } from 'react'
import './App.css'

interface Device {
  device_id: string
  name: string
  device_type: 'router' | 'switch' | 'server'
  ip_address: string
  status: 'online' | 'offline'
}

function App() {
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true

    async function loadDevices() {
      try {
        const response = await fetch('/devices')
        if (!response.ok) {
          throw new Error(`Request failed with status ${response.status}`)
        }
        const data: Device[] = await response.json()
        if (active) {
          setDevices(data)
        }
      } catch (caughtError) {
        if (active) {
          setError(caughtError instanceof Error ? caughtError.message : 'Unable to load devices')
        }
      } finally {
        if (active) {
          setLoading(false)
        }
      }
    }

    loadDevices()
    return () => {
      active = false
    }
  }, [])

  const onlineCount = devices.filter((device) => device.status === 'online').length
  const offlineCount = devices.filter((device) => device.status === 'offline').length

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">Network operations</p>
          <h1>NetPulse</h1>
        </div>
        <span className="health-label">Live inventory</span>
      </header>

      <section className="summary-grid" aria-label="Device status summary">
        <article className="summary-card">
          <p>Total Devices</p>
          <strong>{loading ? '—' : devices.length}</strong>
        </article>
        <article className="summary-card">
          <p>Online Devices</p>
          <strong className="online-value">{loading ? '—' : onlineCount}</strong>
        </article>
        <article className="summary-card">
          <p>Offline Devices</p>
          <strong className="offline-value">{loading ? '—' : offlineCount}</strong>
        </article>
      </section>

      <section className="inventory" aria-labelledby="inventory-heading">
        <div className="inventory-header">
          <h2 id="inventory-heading">Device inventory</h2>
          {!loading && !error && <span>{devices.length} devices</span>}
        </div>

        {loading && <p className="state-message" role="status">Loading devices…</p>}
        {error && <p className="state-message error" role="alert">{error}</p>}
        {!loading && !error && devices.length === 0 && (
          <p className="state-message">No devices are registered.</p>
        )}

        {!loading && !error && devices.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col">ID</th>
                  <th scope="col">Name</th>
                  <th scope="col">Type</th>
                  <th scope="col">IP address</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {[...devices].sort((a, b) => a.device_id.localeCompare(b.device_id)).map((device) => (
                  <tr key={device.device_id}>
                    <td><code>{device.device_id}</code></td>
                    <td>{device.name}</td>
                    <td className="type-cell">{device.device_type}</td>
                    <td>{device.ip_address}</td>
                    <td>
                      <span className={`status ${device.status}`}>
                        {device.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </main>
  )
}

export default App
