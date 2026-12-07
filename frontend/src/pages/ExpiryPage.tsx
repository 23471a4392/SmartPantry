import { useCallback, useEffect, useState } from 'react'
import { Calendar, CheckCircle2, Flame, HeartHandshake, Info, ShieldAlert, Trash2 } from 'lucide-react'
import { CategoryBadge } from '../components/CategoryArt'
import { ExpiryBadge } from '../components/ExpiryBadge'
import { useToast } from '../context/ToastContext'
import { apiFetch } from '../services/api'
import { ExpiryInfo, RecipeMatch } from '../types'

interface ExpiryItem extends ExpiryInfo {
  id: number
  name: string
  category: string
  quantity: number
  unit: string
  storage_location: string
  brand: string
  purchase_date: string | null
  expiry_date: string | null
  notes: string
}

interface ExpiryResponse {
  safety_disclaimer: string
  counts: {
    expired: number
    today: number
    within_3_days: number
    within_7_days: number
    within_30_days: number
    safe: number
    no_expiry: number
  }
  items: ExpiryItem[]
  calendar: Record<string, { id: number; name: string; indicator_color: string; quantity: number; unit: string }[]>
}

const BUCKET_TABS = [
  { key: 'all', label: 'All Tracked' },
  { key: 'expired', label: 'Expired' },
  { key: 'today', label: 'Today' },
  { key: 'within_3_days', label: 'Within 3 Days' },
  { key: 'within_7_days', label: 'Within 7 Days' },
  { key: 'within_30_days', label: 'Within 30 Days' },
  { key: 'safe', label: 'Safe (>30d)' },
] as const

export function ExpiryPage() {
  const { showToast } = useToast()
  const [bucket, setBucket] = useState<string>('all')
  const [view, setView] = useState<'list' | 'calendar'>('list')
  const [data, setData] = useState<ExpiryResponse | null>(null)
  const [rescueRecipes, setRescueRecipes] = useState<RecipeMatch[]>([])
  const [loading, setLoading] = useState(true)

  const [discardTarget, setDiscardTarget] = useState<ExpiryItem | null>(null)
  const [discardReason, setDiscardReason] = useState('Spoiled or past safe quality')
  const [batchDiscardConfirm, setBatchDiscardConfirm] = useState(false)

  const loadExpiry = useCallback(async () => {
    setLoading(true)
    try {
      const [res, rescueRes] = await Promise.all([
        apiFetch<ExpiryResponse>(`/api/expiry?bucket=${bucket}`),
        apiFetch<{ rescue_recipes: RecipeMatch[] }>('/api/expiry/rescue-recipes'),
      ])
      setData(res)
      setRescueRecipes(rescueRes.rescue_recipes)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load expiry data', 'error')
    } finally {
      setLoading(false)
    }
  }, [bucket, showToast])

  useEffect(() => {
    loadExpiry()
  }, [loadExpiry])

  const handleAction = async (item: ExpiryItem, action: 'consumed' | 'discarded' | 'donated' | 'available', reason = '') => {
    try {
      await apiFetch(`/api/expiry/${item.id}/action`, {
        method: 'POST',
        body: JSON.stringify({ action, reason }),
      })
      showToast(`Marked ${item.name} as ${action}.`)
      setDiscardTarget(null)
      loadExpiry()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Action failed', 'error')
    }
  }

  const handleConsumeToday = async () => {
    try {
      const res = await apiFetch<{ message: string }>('/api/expiry/consume-today', { method: 'POST' })
      showToast(res.message)
      loadExpiry()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Consume today failed', 'error')
    }
  }

  const handleBatchDiscardExpired = async () => {
    try {
      const res = await apiFetch<{ message: string }>('/api/expiry/discard-expired', {
        method: 'POST',
      })
      showToast(res.message)
      setBatchDiscardConfirm(false)
      loadExpiry()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Batch discard failed', 'error')
    }
  }

  // Build simple 30-day upcoming + recent calendar grid
  const calendarDates = data ? Object.keys(data.calendar).sort() : []

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Expiry Tracker</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Priority-ranked shelf life alerts, waste prevention actions, and expiry calendar.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {data && data.counts.today > 0 && (
            <button
              type="button"
              onClick={handleConsumeToday}
              className="px-3 py-1.5 rounded-xl text-xs font-semibold border border-[var(--brand-forest)] text-[var(--brand-forest)] hover:bg-[var(--brand-forest)] hover:text-[#F7F1E5] transition-colors inline-flex items-center gap-1.5"
            >
              <CheckCircle2 className="w-3.5 h-3.5" /> Consume Today ({data.counts.today})
            </button>
          )}
          {data && data.counts.expired > 0 && (
            <button
              type="button"
              onClick={() => setBatchDiscardConfirm(true)}
              className="px-3 py-1.5 rounded-xl text-xs font-semibold border border-[var(--status-expired)] text-[var(--status-expired)] hover:bg-[var(--status-expired)] hover:text-white transition-colors inline-flex items-center gap-1.5"
            >
              <Trash2 className="w-3.5 h-3.5" /> Discard All Expired ({data.counts.expired})
            </button>
          )}
          <div className="inline-flex rounded-xl bg-[var(--bg-subtle)] p-1 border border-[var(--border-subtle)] w-fit">
          <button
            type="button"
            onClick={() => setView('list')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
              view === 'list' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : ''
            }`}
          >
            Priority Queue
          </button>
          <button
            type="button"
            onClick={() => setView('calendar')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 ${
              view === 'calendar' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : ''
            }`}
          >
            <Calendar className="w-3.5 h-3.5" /> Expiry Calendar
          </button>
        </div>
        </div>
      </div>

      {/* Explicit Food Safety Disclaimer */}
      <div
        className="sp-card px-4 py-3 flex items-start gap-3 text-xs"
        style={{
          backgroundColor: 'rgba(212, 172, 99, 0.14)',
          borderColor: 'var(--accent-gold)',
        }}
      >
        <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5 text-[var(--accent-terracotta)]" />
        <p className="leading-relaxed">
          <strong>Food Safety Advisory:</strong>{' '}
          {data?.safety_disclaimer ||
            'Expiry and best-before dates are advisory indicators only and do not guarantee food safety. Always inspect ingredients before consumption.'}
        </p>
      </div>

      {rescueRecipes.length > 0 && (
        <div className="sp-card p-4">
          <div className="flex items-center gap-2 mb-2.5">
            <Flame className="w-4 h-4 text-[var(--accent-terracotta)]" />
            <h2 className="font-display text-base font-semibold">Rescue Recipes for Expiring Food</h2>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
            {rescueRecipes.slice(0, 3).map((r) => (
              <div key={r.id} className="p-3 rounded-xl bg-[var(--bg-subtle)]/70 text-xs">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold truncate">{r.title}</span>
                  <span className="font-bold text-[var(--status-safe)] shrink-0">{r.availability_percentage}%</span>
                </div>
                <div className="text-[11px] text-[var(--text-muted)] mt-1">
                  Uses: {r.expiring_ingredients_used.map((e) => e.name).join(', ')}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Bucket Summary Tabs */}
      <div className="flex flex-wrap gap-2">
        {BUCKET_TABS.map((tab) => {
          const count =
            tab.key === 'all'
              ? data?.items.length ?? 0
              : data?.counts[tab.key as keyof ExpiryResponse['counts']] ?? 0
          const active = bucket === tab.key
          return (
            <button
              key={tab.key}
              type="button"
              onClick={() => setBucket(tab.key)}
              className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors inline-flex items-center gap-2 ${
                active
                  ? 'bg-[var(--brand-forest)] text-[#F7F1E5] border-[var(--brand-forest)]'
                  : 'bg-[var(--bg-surface)] border-[var(--border-subtle)] hover:bg-[var(--bg-subtle)]'
              }`}
            >
              <span>{tab.label}</span>
              <span className={`px-1.5 py-0.5 rounded-full text-[11px] tabular-nums ${active ? 'bg-white/20' : 'bg-[var(--bg-subtle)]'}`}>
                {tab.key === 'all' ? (data ? Object.values(data.counts).reduce((a, b) => a + b, 0) : 0) : count}
              </span>
            </button>
          )
        })}
      </div>

      {loading ? (
        <div className="sp-card p-10 text-center text-sm text-[var(--text-muted)]">Checking shelf-life status...</div>
      ) : view === 'calendar' ? (
        <div className="sp-card p-5">
          <h2 className="font-display text-lg font-semibold mb-3">Scheduled Expiry Dates</h2>
          {calendarDates.length === 0 ? (
            <p className="text-sm text-[var(--text-muted)] py-8 text-center">No expiry dates recorded in inventory.</p>
          ) : (
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {calendarDates.map((d) => (
                <div key={d} className="p-3.5 rounded-xl bg-[var(--bg-subtle)]/70 border border-[var(--border-subtle)]">
                  <div className="font-semibold text-sm tabular-nums">{d}</div>
                  <div className="mt-2 space-y-1.5">
                    {data?.calendar[d].map((entry) => (
                      <div key={entry.id} className="flex items-center justify-between text-xs bg-[var(--bg-surface)] px-2.5 py-1.5 rounded-lg">
                        <span className="font-medium truncate">{entry.name}</span>
                        <span className="text-[var(--text-muted)] tabular-nums shrink-0 ml-2">
                          {entry.quantity} {entry.unit}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : !data || data.items.length === 0 ? (
        <div className="sp-card p-10 text-center text-sm text-[var(--text-muted)]">
          No ingredients in this expiry bucket.
        </div>
      ) : (
        <div className="space-y-2.5">
          {data.items.map((item) => (
            <div key={item.id} className="sp-card p-4 flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div className="flex items-start gap-3">
                <CategoryBadge category={item.category} />
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="font-semibold text-base">{item.name}</h3>
                    <ExpiryBadge info={item} />
                  </div>
                  <div className="text-xs text-[var(--text-muted)] mt-1 flex flex-wrap gap-x-3 gap-y-1">
                    <span className="tabular-nums font-medium text-[var(--text-primary)]">
                      {item.quantity} {item.unit}
                    </span>
                    <span>Location: {item.storage_location}</span>
                    {item.expiry_date && <span>Date: {item.expiry_date}</span>}
                    {item.brand && <span>Brand: {item.brand}</span>}
                  </div>
                  {item.notes && (
                    <p className="text-xs text-[var(--text-muted)] mt-1 inline-flex items-center gap-1">
                      <Info className="w-3 h-3" /> {item.notes}
                    </p>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 shrink-0">
                <button
                  type="button"
                  onClick={() => handleAction(item, 'consumed', 'Consumed via Expiry Tracker')}
                  className="sp-btn-primary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Consumed
                </button>
                <button
                  type="button"
                  onClick={() => handleAction(item, 'donated', 'Donated before spoilage')}
                  className="sp-btn-secondary px-3 py-1.5 text-xs inline-flex items-center gap-1.5"
                >
                  <HeartHandshake className="w-3.5 h-3.5" /> Donated
                </button>
                <button
                  type="button"
                  onClick={() => handleAction(item, 'available', 'Inspected and kept available')}
                  className="sp-btn-secondary px-3 py-1.5 text-xs"
                >
                  Keep Available
                </button>
                <button
                  type="button"
                  onClick={() => setDiscardTarget(item)}
                  className="px-3 py-1.5 text-xs font-semibold rounded-[10px] border border-[var(--status-expired)] text-[var(--status-expired)] hover:bg-[var(--status-expired)] hover:text-white transition-colors inline-flex items-center gap-1.5"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Discard
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {discardTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-[2px] p-4">
          <div className="sp-card max-w-md w-full p-5 shadow-xl">
            <h3 className="font-display text-lg font-semibold">Record {discardTarget.name} as Discarded?</h3>
            <p className="text-xs text-[var(--text-muted)] mt-1">
              Removes {discardTarget.quantity} {discardTarget.unit} from active stock and logs waste analytics.
            </p>
            <div className="mt-3">
              <label className="block text-xs font-semibold mb-1">Reason for discarding</label>
              <select
                value={discardReason}
                onChange={(e) => setDiscardReason(e.target.value)}
                className="sp-input w-full"
              >
                <option value="Spoiled or past safe quality">Spoiled or past safe quality</option>
                <option value="Expired before planned meal">Expired before planned meal</option>
                <option value="Overpurchased / surplus">Overpurchased / surplus</option>
                <option value="Damaged packaging">Damaged packaging</option>
              </select>
            </div>
            <div className="flex justify-end gap-2 mt-4">
              <button type="button" onClick={() => setDiscardTarget(null)} className="sp-btn-secondary px-4 py-2 text-xs">
                Cancel
              </button>
              <button
                type="button"
                onClick={() => handleAction(discardTarget, 'discarded', discardReason)}
                className="px-4 py-2 text-xs font-semibold rounded-[10px] text-[#FFFCF6]"
                style={{ backgroundColor: 'var(--status-expired)' }}
              >
                Confirm Discard
              </button>
            </div>
          </div>
        </div>
      )}
      {batchDiscardConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-[2px] p-4">
          <div className="sp-card max-w-md w-full p-5 shadow-xl">
            <h3 className="font-display text-lg font-semibold">Discard all {data?.counts.expired} expired items?</h3>
            <p className="text-xs text-[var(--text-muted)] mt-1.5">
              This clears every expired ingredient from active stock and records corresponding Food Waste Analytics entries.
            </p>
            <div className="flex justify-end gap-2 mt-4">
              <button type="button" onClick={() => setBatchDiscardConfirm(false)} className="sp-btn-secondary px-4 py-2 text-xs">
                Cancel
              </button>
              <button
                type="button"
                onClick={handleBatchDiscardExpired}
                className="px-4 py-2 text-xs font-semibold rounded-[10px] text-[#FFFCF6]"
                style={{ backgroundColor: 'var(--status-expired)' }}
              >
                Discard All Expired
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
