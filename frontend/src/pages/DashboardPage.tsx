import { useCallback, useEffect, useState } from 'react'
import {
  AlertCircle,
  ArrowRight,
  ChefHat,
  Clock,
  Package,
  ShoppingCart,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { CategoryBadge, RecipeBotanicalThumb } from '../components/CategoryArt'
import { ExpiryBadge } from '../components/ExpiryBadge'
import { useToast } from '../context/ToastContext'
import { apiFetch, formatCurrency } from '../services/api'
import { ExpiryInfo, PageKey, RecipeMatch } from '../types'

interface DashboardResponse {
  household: { id: number; name: string; currency: string }
  kpis: {
    total_ingredients: number
    expiring_soon_count: number
    expired_count: number
    low_stock_count: number
    recipes_available_count: number
    total_recipes_count: number
    wastage_count: number
    wastage_estimated_cost: number
    pending_grocery_spend: number
    recent_purchased_spend: number
    today_planned_meals: number
    expiring_value_at_risk?: number
    expired_value_lost?: number
    planned_meals_this_week?: number
    completed_meals_this_week?: number
  }
  recently_added: {
    id: number
    name: string
    category: string
    quantity: number
    unit: string
    storage_location: string
    expiry_date: string | null
  }[]
  upcoming_expiry_alerts: ({
    id: number
    name: string
    category: string
    quantity: number
    unit: string
    expiry_date: string | null
  } & ExpiryInfo)[]
  low_stock_alerts: {
    id: number
    name: string
    category: string
    quantity: number
    unit: string
    min_quantity: number
    storage_location?: string
    suggested_restock_qty?: number
  }[]
  recommended_recipes: RecipeMatch[]
  consumption_overview: {
    date: string
    consumed_items: number
    consumed_value: number
    wasted_value: number
  }[]
}

const CATEGORIES = [
  'All',
  'Vegetables',
  'Fruits',
  'Dairy',
  'Grains',
  'Pulses',
  'Meat',
  'Seafood',
  'Spices',
  'Snacks',
  'Beverages',
  'Frozen foods',
  'Bakery',
  'Other',
]

export function DashboardPage({
  onNavigate,
}: {
  onNavigate: (page: PageKey, extra?: { recipeId?: number }) => void
}) {
  const { showToast } = useToast()
  const [days, setDays] = useState(7)
  const [category, setCategory] = useState('All')
  const [data, setData] = useState<DashboardResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDashboard = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await apiFetch<DashboardResponse>(
        `/api/dashboard?days=${days}&category=${encodeURIComponent(category)}`
      )
      setData(res)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load dashboard.')
    } finally {
      setLoading(false)
    }
  }, [days, category])

  useEffect(() => {
    loadDashboard()
  }, [loadDashboard])

  const currency = data?.household.currency || 'USD'

  const quickRestockToGrocery = async (item: DashboardResponse['low_stock_alerts'][number]) => {
    try {
      await apiFetch('/api/grocery/items', {
        method: 'POST',
        body: JSON.stringify({
          name: item.name,
          category: item.category,
          quantity: item.suggested_restock_qty || 1,
          unit: item.unit,
          source_type: 'low_stock',
          source_ref: 'Dashboard low-stock alert',
        }),
      })
      showToast(`Added ${item.name} to Grocery List.`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to add restock item', 'error')
    }
  }

  return (
    <div className="space-y-5">
      {/* Editorial Header + Working Date & Category Filters */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <span className="text-xs font-semibold uppercase tracking-widest text-[var(--accent-terracotta)]">
            {data?.household.name || 'Kitchen Overview'}
          </span>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold mt-0.5">
            Pantry Command Desk
          </h1>
          <p className="text-sm text-[var(--text-muted)]">
            Live kitchen stock, expiry urgency, matched recipes, and consumption metrics.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-xl bg-[var(--bg-subtle)] p-1 border border-[var(--border-subtle)]">
            {[
              { label: '7D', value: 7 },
              { label: '14D', value: 14 },
              { label: '30D', value: 30 },
              { label: '90D', value: 90 },
            ].map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => setDays(opt.value)}
                className={`px-3 py-1 rounded-lg text-xs font-semibold transition-colors ${
                  days === opt.value
                    ? 'bg-[var(--brand-forest)] text-[#F7F1E5]'
                    : 'text-[var(--text-muted)] hover:text-[var(--text-primary)]'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            aria-label="Filter dashboard by category"
            className="sp-input text-xs py-1.5"
          >
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>
                {c === 'All' ? 'All Categories' : c}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={() => onNavigate('inventory')}
            className="sp-btn-primary px-3 py-1.5 text-xs"
          >
            + Add Stock
          </button>
        </div>
      </div>

      {error && (
        <div className="sp-card p-4 border-[var(--status-expired)] text-sm text-[var(--status-expired)]">
          {error}
        </div>
      )}

      {/* KPI Strip */}
      <div className="grid grid-cols-2 md:grid-cols-4 xl:grid-cols-7 gap-3">
        <button
          type="button"
          onClick={() => onNavigate('inventory')}
          className="sp-card sp-card-interactive p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[var(--text-muted)] text-xs font-medium">
            <span>Total Items</span>
            <Package className="w-4 h-4 text-[var(--brand-forest)]" />
          </div>
          <div className="font-display text-2xl font-semibold mt-1.5 tabular-nums">
            {loading ? '—' : data?.kpis.total_ingredients ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">Active pantry stock</div>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('expiry')}
          className="sp-card sp-card-interactive p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[var(--text-muted)] text-xs font-medium">
            <span>Expiring Soon</span>
            <Clock className="w-4 h-4 text-[var(--status-urgent)]" />
          </div>
          <div className="font-display text-2xl font-semibold mt-1.5 tabular-nums text-[var(--status-urgent)]">
            {loading ? '—' : data?.kpis.expiring_soon_count ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">
            Within 7 days
            {(data?.kpis.expiring_value_at_risk ?? 0) > 0
              ? ` • ~${formatCurrency(data?.kpis.expiring_value_at_risk ?? 0, currency)} at risk`
              : ''}
          </div>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('expiry')}
          className="sp-card sp-card-interactive p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[var(--text-muted)] text-xs font-medium">
            <span>Expired</span>
            <AlertCircle className="w-4 h-4 text-[var(--status-expired)]" />
          </div>
          <div className="font-display text-2xl font-semibold mt-1.5 tabular-nums text-[var(--status-expired)]">
            {loading ? '—' : data?.kpis.expired_count ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">Needs action</div>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('grocery')}
          className="sp-card sp-card-interactive p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[var(--text-muted)] text-xs font-medium">
            <span>Low Stock</span>
            <Sparkles className="w-4 h-4 text-[var(--accent-gold)]" />
          </div>
          <div className="font-display text-2xl font-semibold mt-1.5 tabular-nums">
            {loading ? '—' : data?.kpis.low_stock_count ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">At/below min level</div>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('recipes')}
          className="sp-card sp-card-interactive p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[var(--text-muted)] text-xs font-medium">
            <span>Recipes Ready</span>
            <ChefHat className="w-4 h-4 text-[var(--status-safe)]" />
          </div>
          <div className="font-display text-2xl font-semibold mt-1.5 tabular-nums text-[var(--status-safe)]">
            {loading ? '—' : data?.kpis.recipes_available_count ?? 0}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">
            Of {data?.kpis.total_recipes_count ?? 0} recipes
          </div>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('analytics')}
          className="sp-card sp-card-interactive p-3.5 text-left"
        >
          <div className="flex items-center justify-between text-[var(--text-muted)] text-xs font-medium">
            <span>Food Wastage</span>
            <Trash2 className="w-4 h-4 text-[var(--accent-terracotta)]" />
          </div>
          <div className="font-display text-xl font-semibold mt-1.5 tabular-nums">
            {loading ? '—' : formatCurrency(data?.kpis.wastage_estimated_cost ?? 0, currency)}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">
            Est. ({data?.kpis.wastage_count ?? 0} items / {days}d)
          </div>
        </button>

        <button
          type="button"
          onClick={() => onNavigate('grocery')}
          className="sp-card sp-card-interactive p-3.5 text-left col-span-2 md:col-span-1"
        >
          <div className="flex items-center justify-between text-[var(--text-muted)] text-xs font-medium">
            <span>Est. Grocery</span>
            <ShoppingCart className="w-4 h-4 text-[var(--brand-forest)]" />
          </div>
          <div className="font-display text-xl font-semibold mt-1.5 tabular-nums">
            {loading ? '—' : formatCurrency(data?.kpis.pending_grocery_spend ?? 0, currency)}
          </div>
          <div className="text-[11px] text-[var(--text-muted)] mt-0.5">Active pending list</div>
        </button>
      </div>

      {/* Main Bento Row: Consumption Chart + Upcoming Expiry Alerts */}
      <div className="grid lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 sp-card p-4 sm:p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="font-display text-lg font-semibold">Consumption vs. Wastage Overview</h2>
              <p className="text-xs text-[var(--text-muted)]">
                Estimated value consumed vs. discarded over the selected {days}-day window
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('analytics')}
              className="text-xs font-semibold text-[var(--accent-terracotta)] hover:underline inline-flex items-center gap-1"
            >
              Deep Analytics <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <div className="h-60 w-full">
            {data && data.consumption_overview.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={data.consumption_overview} margin={{ top: 8, right: 10, left: -12, bottom: 0 }}>
                  <defs>
                    <linearGradient id="spConsumed" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#183D32" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#183D32" stopOpacity={0.02} />
                    </linearGradient>
                    <linearGradient id="spWasted" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#C66B4E" stopOpacity={0.35} />
                      <stop offset="95%" stopColor="#C66B4E" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'var(--bg-surface)',
                      border: '1px solid var(--border-subtle)',
                      borderRadius: '10px',
                      fontSize: '12px',
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="consumed_value"
                    name="Est. Consumed ($)"
                    stroke="#183D32"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#spConsumed)"
                  />
                  <Area
                    type="monotone"
                    dataKey="wasted_value"
                    name="Est. Wasted ($)"
                    stroke="#C66B4E"
                    strokeWidth={2}
                    fillOpacity={1}
                    fill="url(#spWasted)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-[var(--text-muted)]">
                No consumption records in this period yet.
              </div>
            )}
          </div>
        </div>

        <div className="lg:col-span-5 sp-card p-4 sm:p-5 flex flex-col">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="font-display text-lg font-semibold">Upcoming Expiry Alerts</h2>
              <p className="text-xs text-[var(--text-muted)]">Priority queue — rescue or inspect soon</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('expiry')}
              className="text-xs font-semibold text-[var(--accent-terracotta)] hover:underline inline-flex items-center gap-1"
            >
              Open Tracker <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="flex-1 divide-y divide-[var(--border-subtle)] overflow-y-auto max-h-60">
            {!data || data.upcoming_expiry_alerts.length === 0 ? (
              <div className="py-10 text-center text-sm text-[var(--text-muted)]">
                No expired or urgent items in this filter.
              </div>
            ) : (
              data.upcoming_expiry_alerts.map((item) => (
                <div key={item.id} className="py-2.5 flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <CategoryBadge category={item.category} size="sm" />
                    <div className="min-w-0">
                      <div className="text-sm font-medium truncate">{item.name}</div>
                      <div className="text-xs text-[var(--text-muted)] tabular-nums">
                        {item.quantity} {item.unit}
                      </div>
                    </div>
                  </div>
                  <ExpiryBadge info={item} />
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Bottom Row: Today's Recommended Recipes + Recently Added Ingredients */}
      <div className="grid lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 sp-card p-4 sm:p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="font-display text-lg font-semibold">Today&apos;s Recommended Recipes</h2>
              <p className="text-xs text-[var(--text-muted)]">
                Ranked locally by pantry availability &amp; expiring ingredients rescue
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('recipes')}
              className="text-xs font-semibold text-[var(--accent-terracotta)] hover:underline inline-flex items-center gap-1"
            >
              All Recipes <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="grid sm:grid-cols-2 gap-3">
            {data?.recommended_recipes.map((r) => (
              <button
                key={r.id}
                type="button"
                onClick={() => onNavigate('recipes', { recipeId: r.id })}
                className="sp-card sp-card-interactive p-3.5 text-left flex gap-3 items-start"
              >
                <RecipeBotanicalThumb cuisine={r.cuisine} mealType={r.meal_type} />
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm truncate">{r.title}</span>
                    <span
                      className="text-[11px] font-bold px-2 py-0.5 rounded-full shrink-0"
                      style={{
                        backgroundColor: r.is_fully_available
                          ? 'rgba(46, 111, 78, 0.14)'
                          : 'rgba(212, 172, 99, 0.22)',
                        color: r.is_fully_available ? 'var(--status-safe)' : 'var(--status-upcoming)',
                      }}
                    >
                      {r.availability_percentage}%
                    </span>
                  </div>
                  <div className="text-xs text-[var(--text-muted)] mt-0.5">
                    {r.cuisine} • {r.total_time_minutes} min • {r.difficulty}
                  </div>
                  <div className="flex flex-wrap gap-1.5 mt-2">
                    {r.uses_expiring_ingredients && (
                      <span
                        className="text-[10px] font-semibold px-2 py-0.5 rounded-full"
                        style={{
                          backgroundColor: 'rgba(198, 107, 78, 0.14)',
                          color: 'var(--accent-terracotta)',
                        }}
                      >
                        Uses expiring ({r.expiring_ingredients_used.map((e) => e.name).slice(0, 2).join(', ')})
                      </span>
                    )}
                    {r.missing_count > 0 && (
                      <span className="text-[10px] text-[var(--text-muted)]">
                        {r.missing_count} missing item{r.missing_count > 1 ? 's' : ''}
                      </span>
                    )}
                  </div>
                </div>
              </button>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5 sp-card p-4 sm:p-5">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h2 className="font-display text-lg font-semibold">Recently Added &amp; Low Stock</h2>
              <p className="text-xs text-[var(--text-muted)]">Latest pantry entries &amp; restock watchlist</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('inventory')}
              className="text-xs font-semibold text-[var(--accent-terracotta)] hover:underline inline-flex items-center gap-1"
            >
              Manage Stock <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="space-y-2">
            {data?.low_stock_alerts && data.low_stock_alerts.length > 0 && (
              <div className="mb-3 pb-3 border-b border-[var(--border-subtle)] space-y-1.5">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--accent-terracotta)]">
                  Low-Stock Restock Queue
                </div>
                {data.low_stock_alerts.slice(0, 3).map((low) => (
                  <div
                    key={`low-${low.id}`}
                    className="flex items-center justify-between px-3 py-1.5 rounded-xl bg-[var(--bg-subtle)]/80 text-xs"
                  >
                    <span className="truncate font-medium">
                      {low.name} ({low.quantity} {low.unit})
                    </span>
                    <button
                      type="button"
                      onClick={() => quickRestockToGrocery(low)}
                      className="sp-btn-secondary px-2 py-1 text-[11px] shrink-0"
                    >
                      + Grocery
                    </button>
                  </div>
                ))}
              </div>
            )}

            {data?.recently_added.slice(0, 5).map((item) => (
              <div
                key={item.id}
                className="flex items-center justify-between px-3 py-2 rounded-xl bg-[var(--bg-subtle)]/60"
              >
                <div className="flex items-center gap-2.5 min-w-0">
                  <CategoryBadge category={item.category} size="sm" />
                  <div className="min-w-0">
                    <div className="text-sm font-medium truncate">{item.name}</div>
                    <div className="text-[11px] text-[var(--text-muted)]">{item.storage_location}</div>
                  </div>
                </div>
                <span className="text-xs font-semibold tabular-nums">
                  {item.quantity} {item.unit}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
