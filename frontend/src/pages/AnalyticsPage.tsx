import { useCallback, useEffect, useState } from 'react'
import { Download, Info, Sparkles } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { apiFetch, formatCurrency } from '../services/api'

interface AnalyticsResponse {
  period_days: number
  total_ingredients_consumed: number
  total_consumed_estimated_value: number
  food_items_discarded: number
  food_items_donated: number
  estimated_money_wasted: number
  estimated_saved_cost?: number
  waste_reduction_tip?: string
  food_utilization_percentage: number
  most_wasted_categories: { category: string; count: number; estimated_cost: number; quantity: number }[]
  category_efficiency?: { category: string; consumed_value: number; wasted_value: number; efficiency_percentage: number }[]
  monthly_wastage_trends: {
    period: string
    consumed_count: number
    wasted_count: number
    consumed_value: number
    wasted_value: number
  }[]
  frequently_consumed_ingredients: { name: string; count: number; estimated_value: number; unit: string }[]
  grocery_purchase_trends: { category: string; items_bought: number; estimated_spend: number }[]
  insights: string[]
  financial_assumptions: string
}

const WARM_PALETTE = ['#C66B4E', '#D4AC63', '#183D32', '#A8B89A', '#8B6F47', '#6A6E65']

export function AnalyticsPage() {
  const { user } = useAuth()
  const { showToast } = useToast()
  const currency = user?.active_household?.default_currency || user?.currency || 'USD'

  const [days, setDays] = useState(30)
  const [data, setData] = useState<AnalyticsResponse | null>(null)
  const [loading, setLoading] = useState(true)

  const loadAnalytics = useCallback(async () => {
    setLoading(true)
    try {
      const res = await apiFetch<AnalyticsResponse>(`/api/analytics?days=${days}`)
      setData(res)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load analytics', 'error')
    } finally {
      setLoading(false)
    }
  }, [days, showToast])

  useEffect(() => {
    loadAnalytics()
  }, [loadAnalytics])

  const handleExportReport = async () => {
    try {
      const csv = await apiFetch<string>(`/api/analytics/export/csv?days=${days}`)
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `smartpantry_analytics_${days}d.csv`
      a.click()
      URL.revokeObjectURL(url)
      showToast('Exported analytics CSV report.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Report export failed', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Food Waste &amp; Utilization Analytics</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Live calculations derived from stored consumption transactions, waste records, and grocery purchases.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={handleExportReport}
            className="sp-btn-secondary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> Export Report CSV
          </button>
          <div className="inline-flex rounded-xl bg-[var(--bg-subtle)] p-1 border border-[var(--border-subtle)] w-fit">
            {[7, 30, 90, 365].map((d) => (
              <button
                key={d}
                type="button"
                onClick={() => setDays(d)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                  days === d ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : 'text-[var(--text-muted)]'
                }`}
              >
                {d === 365 ? '1 Year' : `${d} Days`}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Transparent Financial Assumptions Banner */}
      <div
        className="sp-card px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs"
        style={{ backgroundColor: 'rgba(168, 184, 154, 0.16)', borderColor: 'var(--brand-sage)' }}
      >
        <div className="flex items-start gap-3 flex-1 min-w-[240px]">
          <Info className="w-4 h-4 shrink-0 mt-0.5 text-[var(--brand-forest)]" />
          <p className="leading-relaxed">
            <strong>Estimated Financial Calculation Note:</strong>{' '}
            {data?.financial_assumptions ||
              'Financial values are estimated from user-recorded unit prices or category-average reference assumptions.'}
            {data?.waste_reduction_tip ? ` • Tip: ${data.waste_reduction_tip}` : ''}
          </p>
        </div>
        {data && (
          <span className="px-3 py-1 rounded-full bg-[var(--brand-forest)] text-[#F7F1E5] font-semibold tabular-nums shrink-0">
            Est. Value Saved: {formatCurrency(data.estimated_saved_cost ?? data.total_consumed_estimated_value, currency)}
          </span>
        )}
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="sp-card p-4">
          <div className="text-xs text-[var(--text-muted)]">Utilization Rate</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-1 text-[var(--status-safe)]">
            {loading ? '—' : `${data?.food_utilization_percentage ?? 100}%`}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">Consumed + donated share</div>
        </div>
        <div className="sp-card p-4">
          <div className="text-xs text-[var(--text-muted)]">Ingredients Consumed</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-1">
            {loading ? '—' : data?.total_ingredients_consumed ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">
            Est. {formatCurrency(data?.total_consumed_estimated_value ?? 0, currency)}
          </div>
        </div>
        <div className="sp-card p-4">
          <div className="text-xs text-[var(--text-muted)]">Items Discarded</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-1 text-[var(--accent-terracotta)]">
            {loading ? '—' : data?.food_items_discarded ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">Waste events logged</div>
        </div>
        <div className="sp-card p-4">
          <div className="text-xs text-[var(--text-muted)]">Est. Money Wasted</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-1 text-[var(--status-expired)]">
            {loading ? '—' : formatCurrency(data?.estimated_money_wasted ?? 0, currency)}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">Estimated cost</div>
        </div>
        <div className="sp-card p-4 col-span-2 lg:col-span-1">
          <div className="text-xs text-[var(--text-muted)]">Items Donated</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-1">
            {loading ? '—' : data?.food_items_donated ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">Shared before expiry</div>
        </div>
      </div>

      {/* Insights Strip */}
      {data && data.insights.length > 0 && (
        <div className="sp-card p-4 flex flex-wrap gap-3">
          {data.insights.map((msg, idx) => (
            <div key={idx} className="inline-flex items-center gap-2 text-xs px-3 py-1.5 rounded-full bg-[var(--bg-subtle)]">
              <Sparkles className="w-3.5 h-3.5 text-[var(--accent-gold)] shrink-0" />
              <span>{msg}</span>
            </div>
          ))}
        </div>
      )}

      {/* Charts Grid */}
      <div className="grid lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 sp-card p-4 sm:p-5">
          <h2 className="font-display text-lg font-semibold">Consumption vs. Wastage Trend</h2>
          <p className="text-xs text-[var(--text-muted)] mb-3">Event counts across recent periods</p>
          <div className="h-64 w-full">
            {data && data.monthly_wastage_trends.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.monthly_wastage_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                  <XAxis dataKey="period" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-surface)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                  <Bar dataKey="consumed_count" name="Consumed Logs" fill="#183D32" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="wasted_count" name="Discarded Logs" fill="#C66B4E" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-[var(--text-muted)]">No trend records yet.</div>
            )}
          </div>
        </div>

        <div className="lg:col-span-5 sp-card p-4 sm:p-5">
          <h2 className="font-display text-lg font-semibold">Most Wasted Categories (Est. Cost)</h2>
          <p className="text-xs text-[var(--text-muted)] mb-3">Share of estimated discarded food value</p>
          <div className="h-64 w-full">
            {data && data.most_wasted_categories.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.most_wasted_categories}
                    dataKey="estimated_cost"
                    nameKey="category"
                    innerRadius={45}
                    outerRadius={82}
                    paddingAngle={3}
                  >
                    {data.most_wasted_categories.map((_, i) => (
                      <Cell key={i} fill={WARM_PALETTE[i % WARM_PALETTE.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(val: number) => formatCurrency(val, currency)}
                    contentStyle={{
                      backgroundColor: 'var(--bg-surface)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '12px' }} />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-[var(--text-muted)]">
                Zero discarded items recorded in this window!
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-6 sp-card p-4 sm:p-5">
          <h2 className="font-display text-lg font-semibold mb-3">Frequently Consumed Ingredients</h2>
          {!data || data.frequently_consumed_ingredients.length === 0 ? (
            <p className="text-sm text-[var(--text-muted)]">No consumption logs yet.</p>
          ) : (
            <div className="space-y-2">
              {data.frequently_consumed_ingredients.map((item, idx) => (
                <div key={idx} className="flex items-center justify-between px-3 py-2 rounded-xl bg-[var(--bg-subtle)]/60 text-xs">
                  <span className="font-medium">{item.name}</span>
                  <span className="tabular-nums text-[var(--text-muted)]">
                    {item.count} log(s) • Est. {formatCurrency(item.estimated_value, currency)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="lg:col-span-6 sp-card p-4 sm:p-5">
          <h2 className="font-display text-lg font-semibold mb-3">Grocery Purchase Trends by Category</h2>
          <div className="h-56 w-full">
            {data && data.grocery_purchase_trends.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.grocery_purchase_trends} layout="vertical" margin={{ left: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                  <XAxis type="number" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <YAxis dataKey="category" type="category" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} width={85} />
                  <Tooltip
                    formatter={(val: number) => formatCurrency(val, currency)}
                    contentStyle={{
                      backgroundColor: 'var(--bg-surface)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="estimated_spend" name="Est. Spend" fill="#D4AC63" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-[var(--text-muted)]">
                No completed grocery purchases yet.
              </div>
            )}
          </div>
        </div>
      </div>

      {data?.category_efficiency && data.category_efficiency.length > 0 && (
        <div className="sp-card p-4 sm:p-5 overflow-x-auto">
          <h2 className="font-display text-lg font-semibold mb-3">Category Efficiency Breakdown</h2>
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-[var(--border-subtle)] text-[var(--text-muted)] uppercase tracking-wider">
                <th className="py-2 pr-3">Category</th>
                <th className="py-2 px-3">Est. Consumed</th>
                <th className="py-2 px-3">Est. Wasted</th>
                <th className="py-2 pl-3 text-right">Efficiency</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {data.category_efficiency.map((row) => (
                <tr key={row.category}>
                  <td className="py-2 pr-3 font-medium">{row.category}</td>
                  <td className="py-2 px-3 tabular-nums">{formatCurrency(row.consumed_value, currency)}</td>
                  <td className="py-2 px-3 tabular-nums text-[var(--accent-terracotta)]">
                    {formatCurrency(row.wasted_value, currency)}
                  </td>
                  <td className="py-2 pl-3 text-right font-semibold tabular-nums text-[var(--status-safe)]">
                    {row.efficiency_percentage}%
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
