import { useEffect, useState, type FormEvent } from 'react'
import { createDevice, getAnalytics, getDevices, type Device, type DeviceAnalytics, type DeviceCreate } from './api'
import './App.css'

const emptyForm: DeviceCreate = {
  device_id: '',
  name: '',
  device_type: 'router',
  ip_address: '',
  status: 'online',
}

function App() {
  const [fullInventory, setFullInventory] = useState<Device[]>([])
  const [devices, setDevices] = useState<Device[]>([])
  const [loading, setLoading] = useState(true)
  const [filterLoading, setFilterLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [formOpen, setFormOpen] = useState(false)
  const [form, setForm] = useState<DeviceCreate>(emptyForm)
  const [formError, setFormError] = useState<string | null>(null)
  const [formSuccess, setFormSuccess] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [analytics, setAnalytics] = useState<DeviceAnalytics | null>(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState<string | null>(null)

  async function loadFullInventory() {
    const data = await getDevices()
    setFullInventory(data)
  }

  useEffect(() => {
    let active = true

    async function loadInitialInventory() {
      try {
        const [full, filtered] = await Promise.all([
          getDevices(),
          getDevices(),
        ])
        if (active) {
          setFullInventory(full)
          setDevices(filtered)
        }
        try {
          const analyticsData = await getAnalytics()
          if (active) setAnalytics(analyticsData)
        } catch (analyticsFailure) {
          if (active) {
            setAnalyticsError(analyticsFailure instanceof Error ? analyticsFailure.message : 'Unable to load analytics')
          }
        }
      } catch (caughtError) {
        if (active) {
          setError(caughtError instanceof Error ? caughtError.message : 'Unable to load devices')
        }
      } finally {
        if (active) {
          setLoading(false)
          setAnalyticsLoading(false)
        }
      }
    }

    loadInitialInventory()
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true

    async function loadFilteredInventory() {
      setFilterLoading(true)
      setError(null)
      try {
        const data = await getDevices({
          search: search.trim() || undefined,
          status: statusFilter || undefined,
          device_type: typeFilter || undefined,
        })
        if (active) setDevices(data)
      } catch (caughtError) {
        if (active) {
          setError(caughtError instanceof Error ? caughtError.message : 'Unable to filter devices')
        }
      } finally {
        if (active) setFilterLoading(false)
      }
    }

    if (!loading) loadFilteredInventory()
    return () => {
      active = false
    }
  }, [search, statusFilter, typeFilter, loading])

  const onlineCount = fullInventory.filter((device) => device.status === 'online').length
  const offlineCount = fullInventory.filter((device) => device.status === 'offline').length

  function clearFilters() {
    setSearch('')
    setStatusFilter('')
    setTypeFilter('')
  }

  function closeForm() {
    setFormOpen(false)
    setFormError(null)
    setFormSuccess(null)
  }

  async function submitDevice(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError(null)
    setFormSuccess(null)

    if (!form.device_id.trim() || !form.name.trim() || !form.ip_address.trim()) {
      setFormError('Device ID, name, and IP address are required.')
      return
    }

    setSubmitting(true)
    try {
      const created = await createDevice({
        ...form,
        device_id: form.device_id.trim(),
        name: form.name.trim(),
        ip_address: form.ip_address.trim(),
      })
      setFormSuccess(`${created.name} registered successfully.`)
      setForm(emptyForm)
      await Promise.all([
        loadFullInventory(),
        getAnalytics().then(setAnalytics),
        getDevices({
          search: search.trim() || undefined,
          status: statusFilter || undefined,
          device_type: typeFilter || undefined,
        }).then(setDevices),
      ])
    } catch (caughtError) {
      setFormError(caughtError instanceof Error ? caughtError.message : 'Device registration failed.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div>
          <p className="eyebrow">Network operations</p>
          <h1>NetPulse</h1>
        </div>
        <button className="add-button" type="button" onClick={() => setFormOpen(true)}>
          + Add Device
        </button>
      </header>

      <section className="summary-grid" aria-label="Device status summary">
        <article className="summary-card">
          <p>Total Devices</p>
          <strong>{loading ? '—' : fullInventory.length}</strong>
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

      <section className="analytics-section" aria-labelledby="analytics-heading">
        <div className="analytics-header">
          <h2 id="analytics-heading">Device &amp; Alert Analytics</h2>
        </div>

        {analyticsLoading && <p className="state-message" role="status">Loading analytics…</p>}
        {analyticsError && <p className="state-message error" role="alert">{analyticsError}</p>}

        {!analyticsLoading && !analyticsError && analytics && (
          <div className="analytics-grid">
            <article className="analytics-panel">
              <h3>Device distribution</h3>
              {(['router', 'switch', 'server'] as const).map((type) => {
                const online = analytics.devices_by_type_status.find((row) => row.device_type === type && row.status === 'online')?.count ?? 0
                const offline = analytics.devices_by_type_status.find((row) => row.device_type === type && row.status === 'offline')?.count ?? 0
                const total = online + offline
                const onlineWidth = total ? (online / total) * 100 : 0
                const offlineWidth = total ? (offline / total) * 100 : 0
                return (
                  <div className="distribution-row" key={type}>
                    <div className="distribution-label">
                      <span>{type}</span>
                      <strong>{total}</strong>
                    </div>
                    <div className="stacked-bar" aria-label={`${type}: ${online} online, ${offline} offline`}>
                      {onlineWidth > 0 && <span className="bar-online" style={{ width: `${onlineWidth}%` }} />}
                      {offlineWidth > 0 && <span className="bar-offline" style={{ width: `${offlineWidth}%` }} />}
                    </div>
                    <div className="bar-key"><span>{online} online</span><span>{offline} offline</span></div>
                  </div>
                )
              })}
            </article>

            <article className="analytics-panel alert-panel">
              <h3>Alert analytics</h3>
              <div className="alert-summary">
                <div><span>Total alerts</span><strong>{analytics.total_alerts}</strong></div>
                <div><span>Repeated devices</span><strong>{analytics.repeated_alert_device_count}</strong></div>
              </div>

              <h4>Repeated-alert devices</h4>
              {analytics.repeated_alert_devices.length === 0 ? (
                <p className="analytics-empty">No devices have repeated alerts.</p>
              ) : (
                <table className="analytics-table">
                  <thead><tr><th>Device</th><th>Alerts</th></tr></thead>
                  <tbody>{analytics.repeated_alert_devices.map((row) => (
                    <tr key={row.device_id}><td>{row.name} <code>{row.device_id}</code></td><td>{row.alert_count}</td></tr>
                  ))}</tbody>
                </table>
              )}

              <h4>Latest alerts</h4>
              {analytics.latest_alerts.length === 0 ? (
                <p className="analytics-empty">No alerts recorded.</p>
              ) : (
                <div className="latest-alerts">
                  {analytics.latest_alerts.map((alert) => (
                    <article className="latest-alert" key={alert.id}>
                      <div><strong>{alert.name}</strong><code>{alert.device_id}</code></div>
                      <p>{alert.message}</p>
                      <time>{new Date(alert.timestamp).toLocaleString()}</time>
                    </article>
                  ))}
                </div>
              )}
            </article>
          </div>
        )}
      </section>

      <section className="inventory" aria-labelledby="inventory-heading">
        <div className="inventory-header">
          <h2 id="inventory-heading">Device inventory</h2>
          <span>{filterLoading ? 'Updating…' : `${devices.length} matching devices`}</span>
        </div>

        <div className="filter-bar" aria-label="Inventory filters">
          <label>
            <span>Search</span>
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Name or IP"
            />
          </label>
          <label>
            <span>Status</span>
            <select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>
              <option value="">All</option>
              <option value="online">Online</option>
              <option value="offline">Offline</option>
            </select>
          </label>
          <label>
            <span>Device type</span>
            <select value={typeFilter} onChange={(event) => setTypeFilter(event.target.value)}>
              <option value="">All</option>
              <option value="router">Router</option>
              <option value="switch">Switch</option>
              <option value="server">Server</option>
            </select>
          </label>
          <button className="clear-button" type="button" onClick={clearFilters}>Clear Filters</button>
        </div>

        {loading && <p className="state-message" role="status">Loading devices…</p>}
        {error && <p className="state-message error" role="alert">{error}</p>}
        {!loading && !error && filterLoading && <p className="state-message" role="status">Loading matches…</p>}
        {!loading && !error && !filterLoading && devices.length === 0 && (
          <p className="state-message">No devices match the selected filters.</p>
        )}

        {!loading && !error && !filterLoading && devices.length > 0 && (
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
                {devices.map((device) => (
                  <tr key={device.device_id}>
                    <td><code>{device.device_id}</code></td>
                    <td>{device.name}</td>
                    <td className="type-cell">{device.device_type}</td>
                    <td>{device.ip_address}</td>
                    <td><span className={`status ${device.status}`}>{device.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {formOpen && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => {
          if (event.target === event.currentTarget) closeForm()
        }}>
          <section className="device-modal" role="dialog" aria-modal="true" aria-labelledby="add-device-title">
            <div className="modal-header">
              <h2 id="add-device-title">Add Device</h2>
              <button className="icon-button" type="button" onClick={closeForm} aria-label="Close form">×</button>
            </div>

            {formSuccess && <p className="form-success" role="status">{formSuccess}</p>}
            {formError && <p className="form-error" role="alert">{formError}</p>}

            <form className="device-form" onSubmit={submitDevice}>
              <label>
                <span>Device ID</span>
                <input value={form.device_id} onChange={(event) => setForm({ ...form, device_id: event.target.value })} required />
              </label>
              <label>
                <span>Device name</span>
                <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required />
              </label>
              <label>
                <span>Device type</span>
                <select value={form.device_type} onChange={(event) => setForm({ ...form, device_type: event.target.value as DeviceCreate['device_type'] })}>
                  <option value="router">Router</option>
                  <option value="switch">Switch</option>
                  <option value="server">Server</option>
                </select>
              </label>
              <label>
                <span>IP address</span>
                <input value={form.ip_address} onChange={(event) => setForm({ ...form, ip_address: event.target.value })} required />
              </label>
              <label>
                <span>Status</span>
                <select value={form.status} onChange={(event) => setForm({ ...form, status: event.target.value as DeviceCreate['status'] })}>
                  <option value="online">Online</option>
                  <option value="offline">Offline</option>
                </select>
              </label>

              <div className="form-actions">
                <button className="clear-button" type="button" onClick={closeForm}>Cancel</button>
                <button className="submit-button" type="submit" disabled={submitting}>
                  {submitting ? 'Adding…' : 'Add Device'}
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </main>
  )
}

export default App
