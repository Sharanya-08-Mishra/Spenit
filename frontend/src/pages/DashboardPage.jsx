import { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts'
import {
  Wallet,
  TrendingUp,
  Coffee,
  AlertTriangle,
  Plus,
  Database,
  ArrowUpRight,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { formatINR, getDashboardSummary } from '../services/finance'

const COLORS = ['#0f5132', '#2563eb', '#d97706', '#7c3aed', '#be123c', '#0d9488', '#64748b']

export default function DashboardPage() {
  const { user, token } = useAuth()
  const { refreshKey, onSeedDemo, seeding } = useOutletContext()
  const today = new Date()
  const [summary, setSummary] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let alive = true
    setLoading(true)
    getDashboardSummary(token, today.getFullYear(), today.getMonth() + 1)
      .then((data) => {
        if (alive) setSummary(data)
      })
      .finally(() => {
        if (alive) setLoading(false)
      })
    return () => {
      alive = false
    }
  }, [token, refreshKey])

  const firstName = user?.full_name?.split(' ')[0] || 'Student'
  const pctBudget =
    summary && summary.total_budget > 0
      ? Math.min(100, Math.round((summary.total_spent / summary.total_budget) * 100))
      : 0

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <p className="eyebrow">Woxsen Campus Finance</p>
          <h1>Welcome back, {firstName}</h1>
          <p className="muted">
            {today.toLocaleString('en-IN', { month: 'long', year: 'numeric' })} overview
          </p>
        </div>
        <div className="header-actions">
          {summary && summary.total_spent === 0 && (
            <button type="button" className="btn btn-ghost" onClick={onSeedDemo} disabled={seeding}>
              <Database size={16} />
              <span>{seeding ? 'Loading…' : 'Load Demo Data'}</span>
            </button>
          )}
          <Link to="/expenses" className="btn btn-primary">
            <Plus size={16} />
            <span>Add Expense</span>
          </Link>
        </div>
      </div>

      {loading && !summary ? (
        <div className="panel muted">Loading your dashboard…</div>
      ) : (
        <>
          <section className="kpi-grid">
            <div className="kpi-card">
              <div className="kpi-top">
                <span>Monthly Spent</span>
                <Wallet size={18} className="accent-mint" />
              </div>
              <div className="kpi-val">{formatINR(summary?.total_spent)}</div>
              <div className="kpi-sub">
                {summary?.total_budget > 0
                  ? `${pctBudget}% of ${formatINR(summary.total_budget)} budget`
                  : 'No monthly budget set yet'}
              </div>
              {summary?.total_budget > 0 && (
                <div className="progress-track">
                  <div
                    className={`progress-fill${pctBudget >= 90 ? ' danger' : pctBudget >= 75 ? ' warn' : ''}`}
                    style={{ width: `${pctBudget}%` }}
                  />
                </div>
              )}
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Remaining Budget</span>
                <TrendingUp size={18} className="accent-cyan" />
              </div>
              <div className={`kpi-val${(summary?.remaining || 0) < 0 ? ' text-danger' : ''}`}>
                {formatINR(summary?.remaining)}
              </div>
              <div className="kpi-sub">
                Projected month-end: {formatINR(summary?.projected_month_end)}
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Woxsen Campus Spending</span>
                <Coffee size={18} className="accent-amber" />
              </div>
              <div className="kpi-val">{formatINR(summary?.campus_spent)}</div>
              <div className="kpi-sub">
                Across {summary?.by_vendor?.length || 0} campus vendors
              </div>
            </div>

            <div className="kpi-card">
              <div className="kpi-top">
                <span>Smart Alerts</span>
                <AlertTriangle size={18} className="accent-rose" />
              </div>
              <div className="kpi-val">{summary?.alerts_count || 0}</div>
              <div className="kpi-sub">
                <Link to="/insights" className="inline-link">
                  View insights <ArrowUpRight size={14} />
                </Link>
              </div>
            </div>
          </section>

          <section className="charts-grid">
            <div className="panel">
              <div className="panel-head">
                <h2>Daily Spending Trend</h2>
                <span className="pill">INR</span>
              </div>
              {summary?.daily_trend?.length ? (
                <div style={{ width: '100%', height: 250 }}>
                  <ResponsiveContainer>
                    <AreaChart data={summary.daily_trend}>
                      <defs>
                        <linearGradient id="spendGrad" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#0f5132" stopOpacity={0.22} />
                          <stop offset="95%" stopColor="#0f5132" stopOpacity={0.0} />
                        </linearGradient>
                      </defs>
                      <XAxis dataKey="date" stroke="#8b909a" fontSize={11} tickFormatter={(d) => d.slice(5)} />
                      <YAxis stroke="#8b909a" fontSize={11} tickFormatter={(v) => `₹${v}`} />
                      <Tooltip
                        contentStyle={{ background: '#ffffff', border: '1px solid #e5e2db', borderRadius: 8, color: '#14171a' }}
                        formatter={(v) => [formatINR(v), 'Spent']}
                      />
                      <Area
                        type="monotone"
                        dataKey="amount"
                        stroke="#0f5132"
                        strokeWidth={2}
                        fill="url(#spendGrad)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="empty-state">
                  No expenses logged this month. Click <strong>Load Demo Data</strong> or add an expense.
                </div>
              )}
            </div>

            <div className="panel">
              <div className="panel-head">
                <h2>By Category</h2>
              </div>
              {summary?.by_category?.length ? (
                <div className="pie-wrap">
                  <div style={{ width: '100%', height: 210 }}>
                    <ResponsiveContainer>
                      <PieChart>
                        <Pie
                          data={summary.by_category}
                          dataKey="spent"
                          nameKey="name"
                          innerRadius={52}
                          outerRadius={82}
                          paddingAngle={3}
                        >
                          {summary.by_category.map((entry, idx) => (
                            <Cell key={entry.name} fill={COLORS[idx % COLORS.length]} />
                          ))}
                        </Pie>
                        <Tooltip
                          contentStyle={{ background: '#ffffff', border: '1px solid #e5e2db', borderRadius: 8, color: '#14171a' }}
                          formatter={(v) => formatINR(v)}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <ul className="legend-list">
                    {summary.by_category.slice(0, 5).map((c, idx) => (
                      <li key={c.name}>
                        <span className="legend-dot" style={{ background: COLORS[idx % COLORS.length] }} />
                        <span className="legend-name">{c.name}</span>
                        <span className="legend-val">{formatINR(c.spent)}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : (
                <div className="empty-state">Category breakdown appears once expenses are added.</div>
              )}
            </div>
          </section>

          <section className="two-col">
            <div className="panel">
              <div className="panel-head">
                <h2>Woxsen Campus Spending</h2>
                <Link to="/budgets" className="inline-link">Manage</Link>
              </div>
              {summary?.campus_budgets?.length ? (
                <div className="bar-list">
                  {summary.campus_budgets.map((b) => {
                    const pct = Math.min(100, b.percent_used)
                    return (
                      <div key={b.id} className="bar-item">
                        <div className="bar-top">
                          <span>{b.vendor_name}</span>
                          <span>
                            {formatINR(b.spent)} / {formatINR(b.amount)}
                          </span>
                        </div>
                        <div className="progress-track">
                          <div
                            className={`progress-fill${pct >= 90 ? ' danger' : pct >= 75 ? ' warn' : ''}`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    )
                  })}
                </div>
              ) : (
                <div className="empty-state">
                  No campus cafeteria budgets set yet. <Link to="/budgets">Set one up</Link>.
                </div>
              )}
            </div>

            <div className="panel">
              <div className="panel-head">
                <h2>Recent Transactions</h2>
                <Link to="/expenses" className="inline-link">See all</Link>
              </div>
              {summary?.recent_expenses?.length ? (
                <ul className="tx-list">
                  {summary.recent_expenses.map((e) => (
                    <li key={e.id} className="tx-row">
                      <div>
                        <div className="tx-desc">{e.description}</div>
                        <div className="tx-meta">
                          {e.spent_on} · {e.category_name}
                          {e.vendor_name ? ` · ${e.vendor_name}` : ''}
                        </div>
                      </div>
                      <div className="tx-amt">-{formatINR(e.amount)}</div>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="empty-state">No recent transactions.</div>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  )
}
