import { useCallback, useEffect, useState } from 'react'
import { Activity, Download, RotateCcw, Search } from 'lucide-react'
import { EmptyState } from '../components/EmptyState'
import { useToast } from '../context/ToastContext'
import { apiFetch } from '../services/api'

interface ActivityItem {
  id: number
  actor_name: string
  event_type: string
  entity_type: string
  entity_id: number | null
  summary: string
  created_at: string
}

export function ActivityPage() {
  const { showToast } = useToast()
  const [logs, setLogs] = useState<ActivityItem[]>([])
  const [eventTypes, setEventTypes] = useState<string[]>([])
  const [loading, setLoading] = useState(true)

  const [search, setSearch] = useState('')
  const [eventType, setEventType] = useState('All')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')

  const loadLogs = useCallback(async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({ search, event_type: eventType })
      if (dateFrom) params.set('date_from', dateFrom)
      if (dateTo) params.set('date_to', dateTo)
      const res = await apiFetch<{ logs: ActivityItem[]; event_types: string[] }>(`/api/activity?${params.toString()}`)
      setLogs(res.logs)
      setEventTypes(res.event_types)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load activity history', 'error')
    } finally {
      setLoading(false)
    }
  }, [search, eventType, dateFrom, dateTo, showToast])

  useEffect(() => {
    loadLogs()
  }, [loadLogs])

  const handleExportCsv = async () => {
    try {
      const params = new URLSearchParams({ search, event_type: eventType })
      if (dateFrom) params.set('date_from', dateFrom)
      if (dateTo) params.set('date_to', dateTo)
      const csv = await apiFetch<string>(`/api/activity/export/csv?${params.toString()}`)
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'smartpantry_activity_history.csv'
      a.click()
      URL.revokeObjectURL(url)
      showToast('Exported activity log CSV.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Export failed', 'error')
    }
  }

  const clearFilters = () => {
    setSearch('')
    setEventType('All')
    setDateFrom('')
    setDateTo('')
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Pantry Activity History</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Chronological audit trail of inventory additions, edits, consumption, waste, recipes cooked, and meal planning.
          </p>
        </div>

        <div className="flex items-center gap-2">
          {(search || eventType !== 'All' || dateFrom || dateTo) && (
            <button type="button" onClick={clearFilters} className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1">
              <RotateCcw className="w-3.5 h-3.5" /> Reset
            </button>
          )}
          <button type="button" onClick={handleExportCsv} className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>
        </div>
      </div>

      <div className="sp-card p-3.5 grid sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-[var(--text-muted)]" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search summary or member..."
            className="sp-input w-full pl-9"
          />
        </div>
        <select value={eventType} onChange={(e) => setEventType(e.target.value)} className="sp-input" aria-label="Filter by event type">
          <option value="All">All Event Types</option>
          {eventTypes.map((et) => (
            <option key={et} value={et}>
              {et.replace(/_/g, ' ')}
            </option>
          ))}
        </select>
        <input
          type="date"
          value={dateFrom}
          onChange={(e) => setDateFrom(e.target.value)}
          aria-label="From date"
          className="sp-input"
        />
        <input
          type="date"
          value={dateTo}
          onChange={(e) => setDateTo(e.target.value)}
          aria-label="To date"
          className="sp-input"
        />
      </div>

      <div className="sp-card p-4">
        {loading ? (
          <div className="py-10 text-center text-sm text-[var(--text-muted)]">Loading activity logs...</div>
        ) : logs.length === 0 ? (
          <EmptyState
            title="No activity entries match your filters"
            description="Adjust your search query, event type, or date range to view earlier pantry events."
            actionLabel="Reset Filters"
            onAction={clearFilters}
          />
        ) : (
          <div className="divide-y divide-[var(--border-subtle)]">
            {logs.map((log) => (
              <div key={log.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-xl bg-[var(--bg-subtle)] flex items-center justify-center shrink-0 mt-0.5">
                    <Activity className="w-4 h-4 text-[var(--brand-forest)]" />
                  </div>
                  <div>
                    <div className="text-sm font-medium">{log.summary}</div>
                    <div className="text-xs text-[var(--text-muted)] mt-0.5">
                      By <strong>{log.actor_name}</strong> •{' '}
                      <span className="capitalize">{log.event_type.replace(/_/g, ' ')}</span>
                    </div>
                  </div>
                </div>
                <div className="text-xs text-[var(--text-muted)] tabular-nums shrink-0 pl-11 sm:pl-0">
                  {new Date(log.created_at).toLocaleString()}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
