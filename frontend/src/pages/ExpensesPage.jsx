import { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { Plus, Trash2, Search } from 'lucide-react'
import { Alert, Button } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import {
  createExpense,
  createTrip,
  deleteExpense,
  formatINR,
  getCategories,
  getExpenses,
  getTrips,
  getVendors,
} from '../services/finance'

export default function ExpensesPage() {
  const { token } = useAuth()
  const { refreshKey, triggerRefresh } = useOutletContext()
  const today = new Date().toISOString().slice(0, 10)
  const [expenses, setExpenses] = useState([])
  const [categories, setCategories] = useState([])
  const [vendors, setVendors] = useState([])
  const [trips, setTrips] = useState([])
  const [filterCat, setFilterCat] = useState('')
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [showNewTrip, setShowNewTrip] = useState(false)
  const [newTrip, setNewTrip] = useState({
    name: '',
    destination: '',
    total_budget: '',
    start_date: today,
    end_date: today,
  })

  const [form, setForm] = useState({
    amount: '',
    spent_on: today,
    description: '',
    category_id: '',
    vendor_id: '',
    trip_id: '',
  })

  const load = async () => {
    const [ex, ca, ve, tr] = await Promise.all([
      getExpenses(token, filterCat ? { category_id: filterCat } : {}),
      getCategories(token),
      getVendors(token),
      getTrips(token),
    ])
    setExpenses(ex)
    setCategories(ca)
    setVendors(ve)
    setTrips(tr)
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [token, filterCat, refreshKey])

  const onCreateQuickTrip = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const created = await createTrip(token, newTrip)
      setShowNewTrip(false)
      setNewTrip({ name: '', destination: '', total_budget: '', start_date: today, end_date: today })
      await load()
      setForm((f) => ({ ...f, trip_id: String(created.id) }))
      triggerRefresh()
    } catch (err) {
      setError(err.message)
    }
  }

  const onSubmit = async (e) => {
    e.preventDefault()
    setError('')
    if (!form.amount || Number(form.amount) <= 0) {
      setError('Enter a valid positive amount in INR')
      return
    }
    setSaving(true)
    try {
      await createExpense(token, {
        amount: form.amount,
        spent_on: form.spent_on,
        description: form.description || null,
        category_id: form.category_id ? Number(form.category_id) : null,
        vendor_id: form.vendor_id ? Number(form.vendor_id) : null,
        trip_id: form.trip_id ? Number(form.trip_id) : null,
      })
      setForm((f) => ({ ...f, amount: '', description: '' }))
      triggerRefresh()
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const onDelete = async (id) => {
    await deleteExpense(token, id)
    triggerRefresh()
    await load()
  }

  const filtered = expenses.filter((e) => {
    if (!search.trim()) return true
    const q = search.toLowerCase()
    return (
      (e.description || '').toLowerCase().includes(q) ||
      (e.category_name || '').toLowerCase().includes(q) ||
      (e.vendor_name || '').toLowerCase().includes(q) ||
      (e.trip_name || '').toLowerCase().includes(q)
    )
  })

  const totalShown = filtered.reduce((s, e) => s + Number(e.amount), 0)

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <p className="eyebrow">Transactions</p>
          <h1>Expense Tracker</h1>
          <p className="muted">Log personal, campus spending, and trip expenses in INR.</p>
        </div>
      </div>

      <section className="panel">
        <h2 className="panel-title">Add New Expense</h2>
        <Alert>{error}</Alert>
        <form onSubmit={onSubmit} className="inline-form-grid">
          <div className="field">
            <label>Amount (₹)</label>
            <input
              type="number"
              step="0.01"
              min="1"
              placeholder="e.g. 180"
              value={form.amount}
              onChange={(e) => setForm({ ...form, amount: e.target.value })}
              required
            />
          </div>
          <div className="field">
            <label>Date</label>
            <input
              type="date"
              value={form.spent_on}
              onChange={(e) => setForm({ ...form, spent_on: e.target.value })}
              required
            />
          </div>
          <div className="field">
            <label>Category</label>
            <select
              value={form.category_id}
              onChange={(e) => setForm({ ...form, category_id: e.target.value })}
            >
              <option value="">Select category…</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
          <div className="field">
            <label>Campus Vendor (optional)</label>
            <select
              value={form.vendor_id}
              onChange={(e) => setForm({ ...form, vendor_id: e.target.value })}
            >
              <option value="">None / Off-campus</option>
              <optgroup label="Food and Beverages">
                {vendors
                  .filter((v) => v.vendor_type !== 'Laundry')
                  .map((v) => (
                    <option key={v.id} value={v.id}>{v.name}</option>
                  ))}
              </optgroup>
              <optgroup label="Laundry">
                {vendors
                  .filter((v) => v.vendor_type === 'Laundry')
                  .map((v) => (
                    <option key={v.id} value={v.id}>{v.name}</option>
                  ))}
              </optgroup>
            </select>
          </div>
          <div className="field">
            <label>Trip (optional)</label>
            <select
              value={form.trip_id}
              onChange={(e) => {
                if (e.target.value === '__new__') {
                  setShowNewTrip(true)
                } else {
                  setForm({ ...form, trip_id: e.target.value })
                }
              }}
            >
              <option value="">None</option>
              {trips.map((t) => (
                <option key={t.id} value={t.id}>{t.name}</option>
              ))}
              <option value="__new__">+ Create New Trip</option>
            </select>
          </div>
          <div className="field">
            <label>Description</label>
            <input
              type="text"
              placeholder="e.g. Lunch combo, cab fare"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
          <div className="form-submit-cell">
            <Button type="submit" loading={saving}>
              <Plus size={16} /> Add Expense
            </Button>
          </div>
        </form>

        {showNewTrip && (
          <form onSubmit={onCreateQuickTrip} className="warning-card compact-top">
            <div className="bar-top">
              <strong>Create New Trip</strong>
              <button
                type="button"
                className="btn btn-ghost sm"
                onClick={() => setShowNewTrip(false)}
              >
                Cancel
              </button>
            </div>
            <div className="inline-form-grid">
              <div className="field">
                <label>Trip Name</label>
                <input
                  placeholder="e.g. Coorg Weekend"
                  value={newTrip.name}
                  onChange={(e) => setNewTrip({ ...newTrip, name: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Destination</label>
                <input
                  placeholder="Any destination"
                  value={newTrip.destination}
                  onChange={(e) => setNewTrip({ ...newTrip, destination: e.target.value })}
                />
              </div>
              <div className="field">
                <label>Total Budget (₹)</label>
                <input
                  type="number"
                  min="1"
                  step="0.01"
                  placeholder="e.g. 5000"
                  value={newTrip.total_budget}
                  onChange={(e) => setNewTrip({ ...newTrip, total_budget: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>Start Date</label>
                <input
                  type="date"
                  value={newTrip.start_date}
                  onChange={(e) => setNewTrip({ ...newTrip, start_date: e.target.value })}
                  required
                />
              </div>
              <div className="field">
                <label>End Date</label>
                <input
                  type="date"
                  value={newTrip.end_date}
                  onChange={(e) => setNewTrip({ ...newTrip, end_date: e.target.value })}
                  required
                />
              </div>
              <div className="form-submit-cell">
                <Button type="submit"><Plus size={15} /> Save &amp; Select Trip</Button>
              </div>
            </div>
          </form>
        )}
      </section>

      <section className="panel">
        <div className="panel-head wrap">
          <h2>Transaction History ({filtered.length}) · {formatINR(totalShown)}</h2>
          <div className="filter-row">
            <div className="search-box">
              <Search size={15} />
              <input
                type="text"
                placeholder="Search description or vendor…"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <select value={filterCat} onChange={(e) => setFilterCat(e.target.value)}>
              <option value="">All categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>
        </div>

        {filtered.length ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Description</th>
                  <th>Category</th>
                  <th>Campus Vendor / Trip</th>
                  <th className="right">Amount</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {filtered.map((e) => (
                  <tr key={e.id}>
                    <td className="mono">{e.spent_on}</td>
                    <td>{e.description || '—'}</td>
                    <td><span className="pill">{e.category_name || 'Other'}</span></td>
                    <td className="muted">
                      {[e.vendor_name, e.trip_name].filter(Boolean).join(' · ') || '—'}
                    </td>
                    <td className="right mono strong">{formatINR(e.amount)}</td>
                    <td className="right">
                      <button
                        type="button"
                        className="icon-btn danger-hover"
                        onClick={() => onDelete(e.id)}
                        title="Delete expense"
                      >
                        <Trash2 size={15} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="empty-state">No expenses match your filter.</div>
        )}
      </section>
    </div>
  )
}
