import { useEffect, useState } from 'react'
import { useOutletContext } from 'react-router-dom'
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
} from 'recharts'
import { Sparkles, AlertTriangle, TrendingUp, ShieldAlert, Info } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { formatINR, getInsightsOverview } from '../services/finance'

export default function InsightsPage() {
  const { token } = useAuth()
  const { refreshKey } = useOutletContext()
  const today = new Date()
  const [data, setData] = useState(null)

  useEffect(() => {
    getInsightsOverview(token, today.getFullYear(), today.getMonth() + 1).then(setData)
  }, [token, refreshKey])

  if (!data) return <div className="panel muted">Computing statistical insights…</div>

  return (
    <div className="page-stack">
      <div className="page-header">
        <div>
          <p className="eyebrow">Analytics</p>
          <h1>Smart Spending Insights</h1>
          <p className="muted">Projected monthly expenditure, unusual spending alerts, and overrun warnings.</p>
        </div>
      </div>

      <div className="info-banner">
        <Info size={18} />
        <span>
          <strong>Statistical &amp; Rule-Based Analytics Engine:</strong> {data.disclaimer}
        </span>
      </div>

      <section className="kpi-grid three">
        <div className="kpi-card">
          <div className="kpi-top">
            <span>Spent So Far (Day {data.elapsed_days}/{data.days_in_month})</span>
            <Sparkles size={18} className="accent-mint" />
          </div>
          <div className="kpi-val">{formatINR(data.total_spent)}</div>
          <div className="kpi-sub">Daily burn rate: {formatINR(data.daily_average)}/day</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span>Projected Month-End Spend</span>
            <TrendingUp size={18} className="accent-cyan" />
          </div>
          <div className="kpi-val">{formatINR(data.projected_month_end)}</div>
          <div className="kpi-sub">Linear pace projection for {data.days_in_month} days</div>
        </div>

        <div className="kpi-card">
          <div className="kpi-top">
            <span>Unusual Expenses Flagged</span>
            <AlertTriangle size={18} className="accent-rose" />
          </div>
          <div className="kpi-val">{data.anomalies.length}</div>
          <div className="kpi-sub">Z-score &amp; median-multiplier outlier check</div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-head">
          <h2>Cumulative Spend vs. Projected Trajectory</h2>
          <span className="pill">Actual + Forecast</span>
        </div>
        <div style={{ width: '100%', height: 270 }}>
          <ResponsiveContainer>
            <AreaChart data={data.projection_series}>
              <defs>
                <linearGradient id="projGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0369a1" stopOpacity={0.18} />
                  <stop offset="95%" stopColor="#0369a1" stopOpacity={0} />
                </linearGradient>
                <linearGradient id="actGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#0f5132" stopOpacity={0.22} />
                  <stop offset="95%" stopColor="#0f5132" stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="day" stroke="#8b909a" fontSize={11} />
              <YAxis stroke="#8b909a" fontSize={11} tickFormatter={(v) => `₹${v}`} />
              <Tooltip
                contentStyle={{ background: '#ffffff', border: '1px solid #e5e2db', borderRadius: 8, color: '#14171a' }}
                formatter={(v, name) => [formatINR(v), name === 'actual' ? 'Actual' : 'Projected']}
              />
              <Area
                type="monotone"
                dataKey="projected"
                stroke="#0369a1"
                strokeDasharray="5 5"
                strokeWidth={2}
                fill="url(#projGrad)"
              />
              <Area
                type="monotone"
                dataKey="actual"
                stroke="#0f5132"
                strokeWidth={2}
                fill="url(#actGrad)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="two-col">
        <div className="panel">
          <div className="panel-head">
            <h2><ShieldAlert size={18} /> Budget Overrun Warnings</h2>
          </div>
          {data.overrun_warnings.length ? (
            <div className="bar-list">
              {data.overrun_warnings.map((w) => (
                <div key={w.budget_id} className="warning-card">
                  <div className="bar-top">
                    <strong>{w.label}</strong>
                    <span className={`risk-badge ${w.risk_level}`}>{w.risk_level.toUpperCase()} RISK</span>
                  </div>
                  <div className="muted small">
                    Spent {formatINR(w.spent_so_far)} / {formatINR(w.budget_amount)} · Projected{' '}
                    <strong>{formatINR(w.projected_month_end)}</strong>
                  </div>
                  {w.projected_exhaustion_date && (
                    <div className="small text-danger">
                      Projected to exhaust around {w.projected_exhaustion_date}
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">Set monthly or campus budgets to see overrun forecasts.</div>
          )}
        </div>

        <div className="panel">
          <div className="panel-head">
            <h2><AlertTriangle size={18} /> Unusual Spending Alerts</h2>
          </div>
          {data.anomalies.length ? (
            <div className="bar-list">
              {data.anomalies.map((a) => (
                <div key={a.expense_id} className="warning-card">
                  <div className="bar-top">
                    <strong>{a.description}</strong>
                    <span className="mono strong text-danger">{formatINR(a.amount)}</span>
                  </div>
                  <div className="muted small">
                    {a.spent_on} · {a.category_name}
                    {a.vendor_name ? ` · ${a.vendor_name}` : ''}
                  </div>
                  <div className="small accent-amber">{a.reason}</div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state">
              No unusual spending spikes detected (needs at least 4 expenses in the month).
            </div>
          )}
        </div>
      </section>
    </div>
  )
}
