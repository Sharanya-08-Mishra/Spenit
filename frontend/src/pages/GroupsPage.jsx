import { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import { Users, UserPlus, Plus, CheckCircle2, ArrowRight } from 'lucide-react'
import { Alert, Button } from '../components/ui'
import { useAuth } from '../context/AuthContext'
import {
  addGroupExpense,
  addGroupMember,
  createGroup,
  formatINR,
  getGroupBalances,
  getGroupDetail,
  getGroups,
  settleSplit,
} from '../services/finance'

export default function GroupsPage() {
  const { token } = useAuth()
  const { refreshKey, triggerRefresh } = useOutletContext()
  const [groups, setGroups] = useState([])
  const [selectedId, setSelectedId] = useState(null)
  const [detail, setDetail] = useState(null)
  const [balances, setBalances] = useState(null)
  const [newGroupName, setNewGroupName] = useState('')
  const [memberForm, setMemberForm] = useState({ full_name: '', email: '' })
  const [expForm, setExpForm] = useState({
    amount: '',
    description: '',
    spent_on: new Date().toISOString().slice(0, 10),
    split_type: 'equal',
    customValues: {},
  })
  const [error, setError] = useState('')

  const loadGroups = async () => {
    const list = await getGroups(token)
    setGroups(list)
    if (!selectedId && list.length) setSelectedId(list[0].id)
  }

  const loadDetail = async (id) => {
    if (!id) return
    const [d, b] = await Promise.all([getGroupDetail(token, id), getGroupBalances(token, id)])
    setDetail(d)
    setBalances(b)
  }

  useEffect(() => {
    loadGroups().catch((err) => setError(err.message))
  }, [token, refreshKey])

  useEffect(() => {
    if (selectedId) loadDetail(selectedId).catch((err) => setError(err.message))
  }, [selectedId, token, refreshKey])

  const onCreateGroup = async (e) => {
    e.preventDefault()
    if (!newGroupName.trim()) return
    setError('')
    try {
      const g = await createGroup(token, { name: newGroupName })
      setNewGroupName('')
      setSelectedId(g.id)
      await loadGroups()
    } catch (err) {
      setError(err.message)
    }
  }

  const onAddMember = async (e) => {
    e.preventDefault()
    if (!memberForm.email.trim()) return
    setError('')
    try {
      await addGroupMember(token, selectedId, memberForm)
      setMemberForm({ full_name: '', email: '' })
      await loadDetail(selectedId)
      await loadGroups()
    } catch (err) {
      setError(err.message)
    }
  }

  const onAddExpense = async (e) => {
    e.preventDefault()
    if (!detail || !expForm.amount) return
    setError('')
    try {
      const participants = detail.members.map((m) => ({
        user_id: m.user_id,
        value:
          expForm.split_type === 'equal'
            ? null
            : Number(expForm.customValues[m.user_id] || 0),
      }))
      await addGroupExpense(token, selectedId, {
        amount: expForm.amount,
        spent_on: expForm.spent_on,
        description: expForm.description || 'Shared expense',
        split_type: expForm.split_type,
        participants,
      })
      setExpForm((f) => ({ ...f, amount: '', description: '', customValues: {} }))
      triggerRefresh()
      await loadDetail(selectedId)
      await loadGroups()
    } catch (err) {
      setError(err.message)
    }
  }

  const onSettle = async (splitId) => {
    await settleSplit(token, splitId)
    await loadDetail(selectedId)
  }

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <p className="eyebrow">Bill Splitting</p>
          <h1>Groups & Shared Expenses</h1>
          <p className="muted">Split hostel, outing, and food bills equally or with custom shares.</p>
        </div>
      </div>

      <Alert>{error}</Alert>

      <div className="split-layout">
        <div className="panel">
          <h2 className="panel-title"><Users size={17} /> Your Groups</h2>
          <form onSubmit={onCreateGroup} className="inline-row compact">
            <input
              placeholder="New group name…"
              value={newGroupName}
              onChange={(e) => setNewGroupName(e.target.value)}
            />
            <Button type="submit"><Plus size={15} /> Create</Button>
          </form>

          <ul className="group-list">
            {groups.map((g) => (
              <li key={g.id}>
                <button
                  type="button"
                  className={`group-item${g.id === selectedId ? ' active' : ''}`}
                  onClick={() => setSelectedId(g.id)}
                >
                  <div>
                    <div className="strong">{g.name}</div>
                    <div className="muted small">{g.member_count} members</div>
                  </div>
                  <div className="mono">{formatINR(g.total_spent)}</div>
                </button>
              </li>
            ))}
            {!groups.length && <li className="empty-state">Create a group to start splitting bills.</li>}
          </ul>
        </div>

        <div className="page-stack">
          {detail ? (
            <>
              <div className="panel">
                <div className="panel-head">
                  <h2>{detail.name}</h2>
                  <span className="pill">{detail.members.length} members</span>
                </div>

                <div className="chip-row">
                  {detail.members.map((m) => (
                    <span key={m.user_id} className="member-chip">
                      {m.full_name} {m.role === 'admin' ? '(You)' : ''}
                    </span>
                  ))}
                </div>

                <form onSubmit={onAddMember} className="inline-row compact-top">
                  <input
                    placeholder="Friend's name"
                    value={memberForm.full_name}
                    onChange={(e) => setMemberForm({ ...memberForm, full_name: e.target.value })}
                  />
                  <input
                    type="email"
                    placeholder="friend@woxsen.edu.in"
                    value={memberForm.email}
                    onChange={(e) => setMemberForm({ ...memberForm, email: e.target.value })}
                    required
                  />
                  <Button type="submit" variant="ghost"><UserPlus size={15} /> Add</Button>
                </form>
              </div>

              <div className="panel">
                <h2 className="panel-title">Settlement Balances</h2>
                {balances?.settlements?.length ? (
                  <ul className="settle-list">
                    {balances.settlements.map((s, idx) => (
                      <li key={idx} className="settle-row">
                        <span>
                          <strong>{s.from_name}</strong> <ArrowRight size={14} /> <strong>{s.to_name}</strong>
                        </span>
                        <span className="mono accent-mint strong">{formatINR(s.amount)}</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <div className="empty-state">All settled up! No pending balances.</div>
                )}
              </div>

              <div className="panel">
                <h2 className="panel-title">Add Shared Expense</h2>
                <form onSubmit={onAddExpense} className="inline-form-grid">
                  <div className="field">
                    <label>Amount (₹)</label>
                    <input
                      type="number"
                      step="0.01"
                      min="1"
                      placeholder="e.g. 900"
                      value={expForm.amount}
                      onChange={(e) => setExpForm({ ...expForm, amount: e.target.value })}
                      required
                    />
                  </div>
                  <div className="field">
                    <label>Description</label>
                    <input
                      placeholder="e.g. Pizza night"
                      value={expForm.description}
                      onChange={(e) => setExpForm({ ...expForm, description: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Split Method</label>
                    <select
                      value={expForm.split_type}
                      onChange={(e) => setExpForm({ ...expForm, split_type: e.target.value })}
                    >
                      <option value="equal">Equal split</option>
                      <option value="exact">Exact ₹ amounts</option>
                      <option value="percent">Percentage (%)</option>
                    </select>
                  </div>

                  {expForm.split_type !== 'equal' && (
                    <div className="full-span custom-splits">
                      {detail.members.map((m) => (
                        <div key={m.user_id} className="field">
                          <label>
                            {m.full_name} ({expForm.split_type === 'percent' ? '%' : '₹'})
                          </label>
                          <input
                            type="number"
                            step="0.01"
                            min="0"
                            value={expForm.customValues[m.user_id] ?? ''}
                            onChange={(e) =>
                              setExpForm((f) => ({
                                ...f,
                                customValues: { ...f.customValues, [m.user_id]: e.target.value },
                              }))
                            }
                          />
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="form-submit-cell">
                    <Button type="submit"><Plus size={15} /> Split Expense</Button>
                  </div>
                </form>
              </div>

              <div className="panel">
                <h2 className="panel-title">Group Expenses</h2>
                {detail.expenses.length ? (
                  <div className="bar-list">
                    {detail.expenses.map((e) => (
                      <div key={e.id} className="group-exp-card">
                        <div className="bar-top">
                          <div>
                            <strong>{e.description || 'Shared expense'}</strong>
                            <div className="muted small">Paid by {e.payer_name} · {e.spent_on}</div>
                          </div>
                          <div className="mono strong">{formatINR(e.amount)}</div>
                        </div>
                        <div className="splits-row">
                          {e.splits.map((s) => (
                            <div key={s.id} className={`split-pill${s.is_settled ? ' settled' : ''}`}>
                              <span>{s.user_name}: {formatINR(s.share_amount)}</span>
                              {s.is_settled ? (
                                <CheckCircle2 size={14} className="accent-mint" />
                              ) : (
                                <button
                                  type="button"
                                  className="settle-btn"
                                  onClick={() => onSettle(s.id)}
                                >
                                  Settle
                                </button>
                              )}
                            </div>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="empty-state">No shared expenses in this group yet.</div>
                )}
              </div>
            </>
          ) : (
            <div className="panel empty-state">Select or create a group on the left.</div>
          )}
        </div>
      </div>
    </div>
  )
}
