import { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  Plane,
  Plus,
  Trash2,
  MapPin,
  Calendar,
  Edit2,
  Check,
  X,
  AlertTriangle,
} from 'lucide-react'
import { Alert, Button } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import {
  createExpense,
  createTrip,
  deleteTrip,
  formatINR,
  getCategories,
  getTrips,
  updateTrip,
} from '../services/finance'

export default function TripsPage() {
  const { token } = useAuth()
  const { refreshKey, triggerRefresh } = useOutletContext()
  const today = new Date().toISOString().slice(0, 10)
  const [trips, setTrips] = useState([])
  const [categories, setCategories] = useState([])
  const [form, setForm] = useState({
    name: '',
    destination: '',
    total_budget: '',
    start_date: today,
    end_date: today,
  })
  const [editing, setEditing] = useState(null)
  const [expDrafts, setExpDrafts] = useState({})
  const [error, setError] = useState('')

  const load = async () => {
    const [tr, ca] = await Promise.all([getTrips(token), getCategories(token)])
    setTrips(tr)
    setCategories(ca)
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [token, refreshKey])

  const onCreate = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await createTrip(token, form)
      setForm({ name: '', destination: '', total_budget: '', start_date: today, end_date: today })
      triggerRefresh()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const onSaveEdit = async (e) => {
    e.preventDefault()
    if (!editing) return
    setError('')
    try {
      await updateTrip(token, editing.id, {
        name: editing.name,
        destination: editing.destination || null,
        total_budget: editing.total_budget,
        start_date: editing.start_date,
        end_date: editing.end_date,
      })
      setEditing(null)
      triggerRefresh()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const onLogTripExpense = async (tripId) => {
    const d = expDrafts[tripId]
    if (!d?.amount || Number(d.amount) <= 0) return
    setError('')
    try {
      await createExpense(token, {
        amount: d.amount,
        spent_on: d.spent_on || today,
        description: d.description || 'Trip expense',
        category_id: d.category_id ? Number(d.category_id) : null,
        trip_id: tripId,
      })
      setExpDrafts((prev) => ({
        ...prev,
        [tripId]: { amount: '', description: '', category_id: '', spent_on: today },
      }))
      triggerRefresh()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const onDelete = async (id) => {
    await deleteTrip(token, id)
    triggerRefresh()
    await load()
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <p className="eyebrow">Travel</p>
          <h1>Trip Budget Management</h1>
          <p className="muted">
            Create custom trips to any destination, set fixed budgets, and track trip expenses by category.
          </p>
        </div>
      </div>

      <Alert>{error}</Alert>

      <section className="panel">
        <h2 className="panel-title"><Plane size={17} /> Create a New Trip</h2>
        <form onSubmit={onCreate} className="inline-form-grid">
          <div className="field">
            <label>Trip Name</label>
            <input
              placeholder="e.g. Goa Semester Break, Coorg Roadtrip"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              required
            />
          </div>
          <div className="field">
            <label>Destination</label>
            <input
              placeholder="Any city or destination"
              value={form.destination}
              onChange={(e) => setForm({ ...form, destination: e.target.value })}
            />
          </div>
          <div className="field">
            <label>Total Budget (₹)</label>
            <input
              type="number"
              min="1"
              step="0.01"
              placeholder="e.g. 8000"
              value={form.total_budget}
              onChange={(e) => setForm({ ...form, total_budget: e.target.value })}
              required
            />
          </div>
          <div className="field">
            <label>Start Date</label>
            <input
              type="date"
              value={form.start_date}
              onChange={(e) => setForm({ ...form, start_date: e.target.value })}
              required
            />
          </div>
          <div className="field">
            <label>End Date</label>
            <input
              type="date"
              value={form.end_date}
              onChange={(e) => setForm({ ...form, end_date: e.target.value })}
              required
            />
          </div>
          <div className="form-submit-cell">
            <Button type="submit"><Plus size={15} /> Create Trip</Button>
          </div>
        </form>
      </section>

      <section className="trip-grid">
        {trips.map((t) => {
          const pct = Math.min(100, t.percent_used)
          const isEditing = editing?.id === t.id
          const draft = expDrafts[t.id] || {
            amount: '',
            description: '',
            category_id: '',
            spent_on: today,
          }
          return (
            <article key={t.id} className="panel trip-card">
              {isEditing ? (
                <form onSubmit={onSaveEdit} className="vendor-edit">
                  <div className="field">
                    <label>Trip Name</label>
                    <input
                      value={editing.name}
                      onChange={(e) => setEditing({ ...editing, name: e.target.value })}
                      required
                    />
                  </div>
                  <div className="field">
                    <label>Destination</label>
                    <input
                      value={editing.destination || ''}
                      onChange={(e) => setEditing({ ...editing, destination: e.target.value })}
                    />
                  </div>
                  <div className="inline-row compact">
                    <input
                      type="number"
                      min="1"
                      step="0.01"
                      value={editing.total_budget}
                      onChange={(e) => setEditing({ ...editing, total_budget: e.target.value })}
                      placeholder="Budget ₹"
                      required
                    />
                    <input
                      type="date"
                      value={editing.start_date}
                      onChange={(e) => setEditing({ ...editing, start_date: e.target.value })}
                      required
                    />
                    <input
                      type="date"
                      value={editing.end_date}
                      onChange={(e) => setEditing({ ...editing, end_date: e.target.value })}
                      required
                    />
                  </div>
                  <div className="inline-row">
                    <button type="submit" className="btn btn-primary sm">
                      <Check size={14} /> Save
                    </button>
                    <button type="button" className="btn btn-ghost sm" onClick={() => setEditing(null)}>
                      <X size={14} /> Cancel
                    </button>
                  </div>
                </form>
              ) : (
                <div className="panel-head">
                  <div>
                    <h3>{t.name}</h3>
                    <div className="muted small inline-meta">
                      {t.destination && <span><MapPin size={13} /> {t.destination}</span>}
                      <span><Calendar size={13} /> {t.start_date} → {t.end_date}</span>
                    </div>
                  </div>
                  <div className="inline-row">
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() =>
                        setEditing({
                          id: t.id,
                          name: t.name,
                          destination: t.destination || '',
                          total_budget: String(t.total_budget),
                          start_date: t.start_date,
                          end_date: t.end_date,
                        })
                      }
                      title="Edit trip details"
                    >
                      <Edit2 size={15} />
                    </button>
                    <button
                      type="button"
                      className="icon-btn danger-hover"
                      onClick={() => onDelete(t.id)}
                      title="Delete trip"
                    >
                      <Trash2 size={15} />
                    </button>
                  </div>
                </div>
              )}

              {t.budget_status === 'exceeded' && (
                <div className="alert alert-error small">
                  <AlertTriangle size={14} style={{ verticalAlign: 'middle', marginRight: 6 }} />
                  Budget exceeded by {formatINR(Math.abs(Number(t.remaining)))} ({t.percent_used}% used).
                </div>
              )}
              {t.budget_status === 'approaching' && (
                <div className="info-banner small">
                  <AlertTriangle size={14} />
                  Approaching trip budget limit ({t.percent_used}% used).
                </div>
              )}

              <div className="bar-top">
                <span>Spent: <strong>{formatINR(t.spent)}</strong> ({t.percent_used}%)</span>
                <span>Budget: <strong>{formatINR(t.total_budget)}</strong></span>
              </div>
              <div className="progress-track lg">
                <div
                  className={`progress-fill${t.budget_status === 'exceeded' ? ' danger' : t.budget_status === 'approaching' ? ' warn' : ''}`}
                  style={{ width: `${pct}%` }}
                />
              </div>
              <div className="bar-top small muted">
                <span className={Number(t.remaining) < 0 ? 'text-danger' : 'accent-mint'}>
                  {Number(t.remaining) >= 0
                    ? `${formatINR(t.remaining)} remaining`
                    : `${formatINR(Math.abs(t.remaining))} over budget`}
                </span>
                <span>Daily burn: {formatINR(t.daily_burn_rate)}/day</span>
              </div>

              <div className="inline-row compact compact-top">
                <input
                  type="number"
                  min="1"
                  step="0.01"
                  placeholder="₹ Amount"
                  value={draft.amount}
                  onChange={(e) =>
                    setExpDrafts((p) => ({ ...p, [t.id]: { ...draft, amount: e.target.value } }))
                  }
                />
                <select
                  value={draft.category_id}
                  onChange={(e) =>
                    setExpDrafts((p) => ({ ...p, [t.id]: { ...draft, category_id: e.target.value } }))
                  }
                >
                  <option value="">Category…</option>
                  {categories.map((c) => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
                <input
                  placeholder="Note (flight, hotel, food…)"
                  value={draft.description}
                  onChange={(e) =>
                    setExpDrafts((p) => ({ ...p, [t.id]: { ...draft, description: e.target.value } }))
                  }
                />
                <button
                  type="button"
                  className="btn btn-ghost sm"
                  onClick={() => onLogTripExpense(t.id)}
                >
                  Log
                </button>
              </div>

              {t.expenses?.length > 0 && (
                <ul className="tx-list compact-top">
                  {t.expenses.slice(0, 5).map((e) => (
                    <li key={e.id} className="tx-row">
                      <div>
                        <div className="tx-desc">{e.description || 'Trip expense'}</div>
                        <div className="tx-meta">{e.spent_on} · {e.category_name}</div>
                      </div>
                      <div className="tx-amt">-{formatINR(e.amount)}</div>
                    </li>
                  ))}
                </ul>
              )}
            </article>
          )
        })}
        {!trips.length && (
          <div className="panel empty-state">
            No trips created yet. Use the form above to plan your first custom trip.
          </div>
        )}
      </section>
    </div>
  )
}
