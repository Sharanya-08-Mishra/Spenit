import { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { Coffee, Edit2, Plus, Check, X, Wallet } from 'lucide-react'
import { Alert, Button } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import {
  createVendor,
  formatINR,
  getBudgets,
  getCategories,
  getVendors,
  updateVendor,
  upsertBudget,
} from '../services/finance'

export default function BudgetsPage() {
  const { token } = useAuth()
  const { refreshKey, triggerRefresh } = useOutletContext()
  const today = new Date()
  const year = today.getFullYear()
  const month = today.getMonth() + 1

  const [budgets, setBudgets] = useState([])
  const [vendors, setVendors] = useState([])
  const [categories, setCategories] = useState([])
  const [overallAmt, setOverallAmt] = useState('')
  const [catForm, setCatForm] = useState({ category_id: '', amount: '' })
  const [vendorBudgetDrafts, setVendorBudgetDrafts] = useState({})
  const [newVendor, setNewVendor] = useState({ name: '', vendor_type: 'cafeteria', location: '' })
  const [editingVendor, setEditingVendor] = useState(null)
  const [error, setError] = useState('')

  const load = async () => {
    const [b, v, c] = await Promise.all([
      getBudgets(token, year, month),
      getVendors(token),
      getCategories(token),
    ])
    setBudgets(b)
    setVendors(v)
    setCategories(c)
    const overall = b.find((x) => !x.category_id && !x.vendor_id)
    if (overall) setOverallAmt(String(overall.amount))
  }

  useEffect(() => {
    load().catch((err) => setError(err.message))
  }, [token, refreshKey])

  const overall = budgets.find((b) => !b.category_id && !b.vendor_id)
  const categoryBudgets = budgets.filter((b) => b.category_id && !b.vendor_id)
  const vendorBudgetMap = Object.fromEntries(
    budgets.filter((b) => b.vendor_id).map((b) => [b.vendor_id, b]),
  )

  const saveOverall = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await upsertBudget(token, { year, month, amount: overallAmt })
      triggerRefresh()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const saveVendorBudget = async (vendorId) => {
    const amt = vendorBudgetDrafts[vendorId]
    if (!amt || Number(amt) <= 0) return
    setError('')
    try {
      await upsertBudget(token, { year, month, amount: amt, vendor_id: vendorId })
      setVendorBudgetDrafts((d) => ({ ...d, [vendorId]: '' }))
      triggerRefresh()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const saveCatBudget = async (e) => {
    e.preventDefault()
    if (!catForm.category_id || !catForm.amount) return
    setError('')
    try {
      await upsertBudget(token, {
        year,
        month,
        amount: catForm.amount,
        category_id: Number(catForm.category_id),
      })
      setCatForm({ category_id: '', amount: '' })
      triggerRefresh()
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const onAddVendor = async (e) => {
    e.preventDefault()
    if (!newVendor.name.trim()) return
    setError('')
    try {
      await createVendor(token, newVendor)
      setNewVendor({ name: '', vendor_type: 'cafeteria', location: '' })
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  const onSaveVendorEdit = async () => {
    if (!editingVendor?.name?.trim()) return
    setError('')
    try {
      await updateVendor(token, editingVendor.id, {
        name: editingVendor.name,
        location: editingVendor.location,
      })
      setEditingVendor(null)
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <p className="eyebrow">Budgeting</p>
          <h1>Monthly &amp; Campus Spending</h1>
          <p className="muted">
            Control your overall allowance and set individual monthly budgets for Woxsen campus vendors.
          </p>
        </div>
      </div>

      <Alert>{error}</Alert>

      <section className="panel">
        <div className="panel-head">
          <h2><Wallet size={18} /> Personal Monthly Budget</h2>
          <span className="pill">{today.toLocaleString('en-IN', { month: 'short', year: 'numeric' })}</span>
        </div>
        {overall && (
          <div className="budget-hero">
            <div className="bar-top">
              <strong>Spent {formatINR(overall.spent)} of {formatINR(overall.amount)}</strong>
              <span className={Number(overall.remaining) < 0 ? 'text-danger' : 'accent-mint'}>
                {Number(overall.remaining) >= 0
                  ? `${formatINR(overall.remaining)} remaining`
                  : `${formatINR(Math.abs(overall.remaining))} over budget`}
              </span>
            </div>
            <div className="progress-track lg">
              <div
                className={`progress-fill${overall.percent_used >= 90 ? ' danger' : overall.percent_used >= 75 ? ' warn' : ''}`}
                style={{ width: `${Math.min(100, overall.percent_used)}%` }}
              />
            </div>
          </div>
        )}
        <form onSubmit={saveOverall} className="inline-row">
          <input
            type="number"
            min="100"
            step="100"
            placeholder="Set monthly budget in ₹ (e.g. 12000)"
            value={overallAmt}
            onChange={(e) => setOverallAmt(e.target.value)}
            required
          />
          <Button type="submit">Save Monthly Budget</Button>
        </form>
      </section>

      <section className="panel">
        <div className="panel-head wrap">
          <div>
            <h2><Coffee size={18} /> Woxsen Campus Spending</h2>
            <p className="muted small">
              Food and Beverages (Blue Embers, New Embers, Cup of Joe, Rice, Ink and Water) &amp; Laundry (Wonder Wash).
            </p>
          </div>
        </div>

        <div className="vendor-grid">
          {vendors.map((v) => {
            const vb = vendorBudgetMap[v.id]
            const isEditing = editingVendor?.id === v.id
            const pct = vb ? Math.min(100, vb.percent_used) : 0
            return (
              <div key={v.id} className="vendor-card">
                {isEditing ? (
                  <div className="vendor-edit">
                    <input
                      value={editingVendor.name}
                      onChange={(e) => setEditingVendor({ ...editingVendor, name: e.target.value })}
                      placeholder="Campus vendor name"
                    />
                    <input
                      value={editingVendor.location || ''}
                      onChange={(e) => setEditingVendor({ ...editingVendor, location: e.target.value })}
                      placeholder="Campus location"
                    />
                    <div className="inline-row">
                      <button type="button" className="btn btn-primary sm" onClick={onSaveVendorEdit}>
                        <Check size={14} /> Save
                      </button>
                      <button type="button" className="btn btn-ghost sm" onClick={() => setEditingVendor(null)}>
                        <X size={14} /> Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="vendor-head">
                    <div>
                      <h3>{v.name}</h3>
                      <span className="pill">{v.vendor_type}</span>
                    </div>
                    <button
                      type="button"
                      className="icon-btn"
                      onClick={() => setEditingVendor({ id: v.id, name: v.name, location: v.location })}
                      title="Edit campus vendor"
                    >
                      <Edit2 size={15} />
                    </button>
                  </div>
                )}

                {vb ? (
                  <div className="vendor-budget">
                    <div className="bar-top small">
                      <span>Spent: {formatINR(vb.spent)}</span>
                      <span>Limit: {formatINR(vb.amount)}</span>
                    </div>
                    <div className="progress-track">
                      <div
                        className={`progress-fill${pct >= 90 ? ' danger' : pct >= 75 ? ' warn' : ''}`}
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                    <div className="muted small">
                      {Number(vb.remaining) >= 0
                        ? `${formatINR(vb.remaining)} left`
                        : `${formatINR(Math.abs(vb.remaining))} over`}
                    </div>
                  </div>
                ) : (
                  <div className="muted small">No monthly limit set for this spot yet.</div>
                )}

                <div className="inline-row compact">
                  <input
                    type="number"
                    min="50"
                    placeholder={vb ? 'Update ₹ limit' : 'Set ₹ limit'}
                    value={vendorBudgetDrafts[v.id] || ''}
                    onChange={(e) =>
                      setVendorBudgetDrafts((d) => ({ ...d, [v.id]: e.target.value }))
                    }
                  />
                  <button
                    type="button"
                    className="btn btn-ghost sm"
                    onClick={() => saveVendorBudget(v.id)}
                  >
                    Set
                  </button>
                </div>
              </div>
            )
          })}
        </div>

        <form onSubmit={onAddVendor} className="inline-form-grid compact-top">
          <div className="field">
            <label>Add Campus Spot</label>
            <input
              placeholder="e.g. Oval Cafe"
              value={newVendor.name}
              onChange={(e) => setNewVendor({ ...newVendor, name: e.target.value })}
            />
          </div>
          <div className="field">
            <label>Location</label>
            <input
              placeholder="e.g. Hostel Block A"
              value={newVendor.location}
              onChange={(e) => setNewVendor({ ...newVendor, location: e.target.value })}
            />
          </div>
          <div className="form-submit-cell">
            <Button type="submit" variant="ghost"><Plus size={15} /> Add Vendor</Button>
          </div>
        </form>
      </section>

      <section className="panel">
        <h2 className="panel-title">Category Budgets</h2>
        <div className="bar-list">
          {categoryBudgets.map((b) => (
            <div key={b.id} className="bar-item">
              <div className="bar-top">
                <span>{b.category_name}</span>
                <span>{formatINR(b.spent)} / {formatINR(b.amount)}</span>
              </div>
              <div className="progress-track">
                <div
                  className={`progress-fill${b.percent_used >= 90 ? ' danger' : b.percent_used >= 75 ? ' warn' : ''}`}
                  style={{ width: `${Math.min(100, b.percent_used)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
        <form onSubmit={saveCatBudget} className="inline-row compact-top">
          <select
            value={catForm.category_id}
            onChange={(e) => setCatForm({ ...catForm, category_id: e.target.value })}
            required
          >
            <option value="">Choose category…</option>
            {categories.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <input
            type="number"
            min="50"
            placeholder="Monthly limit in ₹"
            value={catForm.amount}
            onChange={(e) => setCatForm({ ...catForm, amount: e.target.value })}
            required
          />
          <Button type="submit" variant="ghost">Set Category Budget</Button>
        </form>
      </section>
    </div>
  )
}
