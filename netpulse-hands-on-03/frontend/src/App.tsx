import { useEffect, useState, type FormEvent } from 'react'
import { createDevice, getDevices, type Device, type DeviceCreate } from './api'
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
      } catch (caughtError) {
        if (active) {
          setError(caughtError instanceof Error ? caughtError.message : 'Unable to load devices')
        }
      } finally {
        if (active) setLoading(false)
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
      await Promise.all([loadFullInventory(), getDevices({
        search: search.trim() || undefined,
        status: statusFilter || undefined,
        device_type: typeFilter || undefined,
      }).then(setDevices)])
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
