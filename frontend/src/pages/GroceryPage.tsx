import React, { useCallback, useEffect, useState } from 'react'
import { Check, Copy, Edit3, Minus, Plus, Printer, ShoppingBag, Sparkles, Trash2, X } from 'lucide-react'
import { CategoryBadge } from '../components/CategoryArt'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { apiFetch, formatCurrency } from '../services/api'
import { GroceryItem } from '../types'

interface GroceryListMeta {
  id: number
  name: string
  item_count: number
  purchased_count: number
}

interface GrocerySuggestion {
  name: string
  category: string
  suggested_quantity: number
  unit: string
  reason: string
  estimated_price: number
}

interface GroceryResponse {
  list: { id: number; name: string }
  items: GroceryItem[]
  summary: {
    pending_count: number
    purchased_count: number
    estimated_pending_cost: number
    estimated_purchased_cost: number
  }
  frequently_purchased: GroceryItem[]
  purchase_history: GroceryItem[]
  smart_suggestions: GrocerySuggestion[]
}

const CATEGORIES = [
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

export function GroceryPage() {
  const { user } = useAuth()
  const { showToast } = useToast()
  const currency = user?.active_household?.default_currency || user?.currency || 'USD'

  const [lists, setLists] = useState<GroceryListMeta[]>([])
  const [activeListId, setActiveListId] = useState<number | null>(null)
  const [data, setData] = useState<GroceryResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [groupByCategory, setGroupByCategory] = useState(true)
  const [tab, setTab] = useState<'checklist' | 'history'>('checklist')

  // Quick add form
  const [newName, setNewName] = useState('')
  const [newCategory, setNewCategory] = useState('Vegetables')
  const [newQty, setNewQty] = useState('1')
  const [newUnit, setNewUnit] = useState('pcs')
  const [newPrice, setNewPrice] = useState('')

  // New list modal
  const [newListName, setNewListName] = useState('')
  const [creatingList, setCreatingList] = useState(false)

  // Edit item modal
  const [editingItem, setEditingItem] = useState<GroceryItem | null>(null)
  const [editQty, setEditQty] = useState('1')
  const [editUnit, setEditUnit] = useState('pcs')
  const [editPrice, setEditPrice] = useState('0')
  const [editCategory, setEditCategory] = useState('Other')

  const [deleteTarget, setDeleteTarget] = useState<GroceryItem | null>(null)

  const loadGrocery = useCallback(async () => {
    setLoading(true)
    try {
      const listsRes = await apiFetch<{ lists: GroceryListMeta[] }>('/api/grocery/lists')
      setLists(listsRes.lists)
      const targetId = activeListId || listsRes.lists[0]?.id || null
      if (targetId && !activeListId) setActiveListId(targetId)
      const itemsRes = await apiFetch<GroceryResponse>(
        `/api/grocery/items${targetId ? `?grocery_list_id=${targetId}` : ''}`
      )
      setData(itemsRes)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load grocery list', 'error')
    } finally {
      setLoading(false)
    }
  }, [activeListId, showToast])

  useEffect(() => {
    loadGrocery()
  }, [loadGrocery])

  const handleAddItem = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newName.trim()) return
    try {
      const res = await apiFetch<{ merged: boolean; item: GroceryItem }>('/api/grocery/items', {
        method: 'POST',
        body: JSON.stringify({
          grocery_list_id: activeListId,
          name: newName.trim(),
          category: newCategory,
          quantity: Math.max(0.1, Number(newQty) || 1),
          unit: newUnit,
          estimated_price: Math.max(0, Number(newPrice) || 0),
        }),
      })
      showToast(res.merged ? `Merged quantity into existing ${res.item.name}.` : `Added ${res.item.name} to list.`)
      setNewName('')
      setNewQty('1')
      setNewPrice('')
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to add item', 'error')
    }
  }

  const togglePurchased = async (item: GroceryItem, addToPantry = false) => {
    try {
      await apiFetch(`/api/grocery/items/${item.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          purchased: !item.purchased,
          add_to_pantry: addToPantry,
        }),
      })
      showToast(
        !item.purchased
          ? addToPantry
            ? `Purchased ${item.name} and added to Pantry.`
            : `Marked ${item.name} as purchased.`
          : `Moved ${item.name} back to pending.`
      )
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Update failed', 'error')
    }
  }

  const adjustItemQuantity = async (item: GroceryItem, delta: number) => {
    const nextQty = Math.max(0.5, Number((item.quantity + delta).toFixed(2)))
    if (nextQty === item.quantity) return
    try {
      await apiFetch(`/api/grocery/items/${item.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ quantity: nextQty }),
      })
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to adjust quantity', 'error')
    }
  }

  const addSuggestion = async (s: GrocerySuggestion) => {
    try {
      await apiFetch('/api/grocery/items', {
        method: 'POST',
        body: JSON.stringify({
          grocery_list_id: activeListId,
          name: s.name,
          category: s.category,
          quantity: s.suggested_quantity,
          unit: s.unit,
          estimated_price: s.estimated_price,
          source_type: 'low_stock',
          source_ref: s.reason,
        }),
      })
      showToast(`Added suggested item: ${s.name}.`)
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to add suggestion', 'error')
    }
  }

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!editingItem) return
    try {
      await apiFetch(`/api/grocery/items/${editingItem.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          quantity: Math.max(0.1, Number(editQty) || 1),
          unit: editUnit,
          estimated_price: Math.max(0, Number(editPrice) || 0),
          category: editCategory,
        }),
      })
      showToast(`Updated ${editingItem.name}.`)
      setEditingItem(null)
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Update failed', 'error')
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    try {
      await apiFetch(`/api/grocery/items/${deleteTarget.id}`, { method: 'DELETE' })
      showToast(`Removed ${deleteTarget.name}.`)
      setDeleteTarget(null)
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  const handleCreateList = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newListName.trim()) return
    try {
      const created = await apiFetch<{ id: number; name: string }>('/api/grocery/lists', {
        method: 'POST',
        body: JSON.stringify({ name: newListName.trim() }),
      })
      setNewListName('')
      setCreatingList(false)
      setActiveListId(created.id)
      showToast(`Created shopping list "${created.name}".`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not create list', 'error')
    }
  }

  const handleStockAllPurchased = async () => {
    if (!data?.list.id) return
    try {
      const res = await apiFetch<{ message: string }>(`/api/grocery/lists/${data.list.id}/stock-purchased`, {
        method: 'POST',
      })
      showToast(res.message)
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Batch restock failed', 'error')
    }
  }

  const handleClearPurchased = async () => {
    if (!data?.list.id) return
    try {
      const res = await apiFetch<{ message: string }>(`/api/grocery/lists/${data.list.id}/clear-purchased`, {
        method: 'DELETE',
      })
      showToast(res.message)
      loadGrocery()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Clear purchased failed', 'error')
    }
  }

  const handleDeleteCurrentList = async () => {
    if (!activeListId || lists.length <= 1) return
    try {
      const res = await apiFetch<{ message: string }>(`/api/grocery/lists/${activeListId}`, { method: 'DELETE' })
      showToast(res.message)
      setActiveListId(null)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to delete list', 'error')
    }
  }

  const pendingItems = data?.items.filter((i) => !i.purchased) || []
  const purchasedItems = data?.items.filter((i) => i.purchased) || []

  const groupedPending = pendingItems.reduce<Record<string, GroceryItem[]>>((acc, item) => {
    const key = groupByCategory ? item.category : 'All Items'
    acc[key] = acc[key] || []
    acc[key].push(item)
    return acc
  }, {})

  const handleCopyMarkdown = async () => {
    try {
      const q = activeListId ? `?grocery_list_id=${activeListId}` : ''
      const md = await apiFetch<string>(`/api/grocery/export/markdown${q}`)
      if (navigator.clipboard?.writeText) {
        await navigator.clipboard.writeText(md)
        showToast('Copied Markdown checklist to clipboard.')
      } else {
        showToast('Markdown checklist generated.')
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Markdown export failed', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div className="no-print flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Grocery Management</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Duplicate-free shopping checklists, recipe &amp; meal-plan imports, and cost estimates.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            value={activeListId || ''}
            onChange={(e) => setActiveListId(Number(e.target.value))}
            className="sp-input text-xs"
            aria-label="Select shopping list"
          >
            {lists.map((l) => (
              <option key={l.id} value={l.id}>
                {l.name} ({l.item_count} pending)
              </option>
            ))}
          </select>
          <button
            type="button"
            onClick={() => setCreatingList((v) => !v)}
            className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1"
          >
            <Plus className="w-3.5 h-3.5" /> New List
          </button>
          {lists.length > 1 && (
            <button
              type="button"
              onClick={handleDeleteCurrentList}
              className="sp-btn-secondary px-3 py-2 text-xs text-[var(--status-expired)] inline-flex items-center gap-1"
            >
              <Trash2 className="w-3.5 h-3.5" /> Delete List
            </button>
          )}
          <button
            type="button"
            onClick={handleCopyMarkdown}
            className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5"
          >
            <Copy className="w-3.5 h-3.5" /> Copy Markdown
          </button>
          <button
            type="button"
            onClick={() => window.print()}
            className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5"
          >
            <Printer className="w-3.5 h-3.5" /> Print List
          </button>
        </div>
      </div>

      {creatingList && (
        <form onSubmit={handleCreateList} className="no-print sp-card p-3.5 flex gap-2 items-center">
          <input
            type="text"
            required
            value={newListName}
            onChange={(e) => setNewListName(e.target.value)}
            placeholder="e.g. Weekend Farmers Market"
            className="sp-input flex-1"
          />
          <button type="submit" className="sp-btn-primary px-4 py-2 text-xs">Create</button>
          <button type="button" onClick={() => setCreatingList(false)} className="sp-btn-secondary px-3 py-2 text-xs">Cancel</button>
        </form>
      )}

      {/* Summary Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="sp-card p-3.5">
          <div className="text-xs text-[var(--text-muted)]">Pending Items</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-0.5">{data?.summary.pending_count ?? 0}</div>
        </div>
        <div className="sp-card p-3.5">
          <div className="text-xs text-[var(--text-muted)]">Est. Pending Cost</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-0.5">
            {formatCurrency(data?.summary.estimated_pending_cost ?? 0, currency)}
          </div>
        </div>
        <div className="sp-card p-3.5">
          <div className="text-xs text-[var(--text-muted)]">Purchased in List</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-0.5 text-[var(--status-safe)]">
            {data?.summary.purchased_count ?? 0}
          </div>
        </div>
        <div className="sp-card p-3.5">
          <div className="text-xs text-[var(--text-muted)]">Est. Purchased Spend</div>
          <div className="font-display text-2xl font-semibold tabular-nums mt-0.5">
            {formatCurrency(data?.summary.estimated_purchased_cost ?? 0, currency)}
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 space-y-4 print-only-full">
          {/* Manual Add Item Form */}
          <form onSubmit={handleAddItem} className="no-print sp-card p-3.5 grid sm:grid-cols-12 gap-2.5 items-end">
            <div className="sm:col-span-4">
              <label className="block text-[11px] font-semibold mb-1">Item Name</label>
              <input
                type="text"
                required
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="e.g. Whole Milk"
                className="sp-input w-full"
              />
            </div>
            <div className="sm:col-span-3">
              <label className="block text-[11px] font-semibold mb-1">Category</label>
              <select value={newCategory} onChange={(e) => setNewCategory(e.target.value)} className="sp-input w-full">
                {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="block text-[11px] font-semibold mb-1">Qty</label>
              <input
                type="number"
                step="0.1"
                min="0.1"
                value={newQty}
                onChange={(e) => setNewQty(e.target.value)}
                className="sp-input w-full"
              />
            </div>
            <div className="sm:col-span-1">
              <label className="block text-[11px] font-semibold mb-1">Unit</label>
              <input
                type="text"
                value={newUnit}
                onChange={(e) => setNewUnit(e.target.value)}
                className="sp-input w-full"
              />
            </div>
            <div className="sm:col-span-2 flex gap-1.5">
              <input
                type="number"
                step="0.1"
                min="0"
                value={newPrice}
                onChange={(e) => setNewPrice(e.target.value)}
                placeholder="Est $"
                className="sp-input w-full"
                aria-label="Estimated price"
              />
              <button type="submit" className="sp-btn-primary px-3 py-2 shrink-0" aria-label="Add grocery item">
                <Plus className="w-4 h-4" />
              </button>
            </div>
          </form>

          {/* Checklist vs Purchase History Tabs */}
          <div className="no-print flex items-center justify-between">
            <div className="inline-flex rounded-xl bg-[var(--bg-subtle)] p-1 border border-[var(--border-subtle)]">
              <button
                type="button"
                onClick={() => setTab('checklist')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                  tab === 'checklist' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : ''
                }`}
              >
                Shopping Checklist
              </button>
              <button
                type="button"
                onClick={() => setTab('history')}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${
                  tab === 'history' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : ''
                }`}
              >
                Purchase History &amp; Frequent
              </button>
            </div>

            {tab === 'checklist' && (
              <label className="text-xs inline-flex items-center gap-1.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={groupByCategory}
                  onChange={(e) => setGroupByCategory(e.target.checked)}
                />
                Group by category
              </label>
            )}
          </div>

          {loading ? (
            <div className="sp-card p-8 text-center text-sm text-[var(--text-muted)]">Loading grocery items...</div>
          ) : tab === 'checklist' ? (
            <div className="space-y-3">
              {pendingItems.length === 0 ? (
                <div className="sp-card p-8 text-center text-sm text-[var(--text-muted)]">
                  Your shopping checklist is clear! Add items above or import missing ingredients from recipes.
                </div>
              ) : (
                Object.entries(groupedPending).map(([group, groupItems]) => (
                  <div key={group} className="sp-card p-4">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-2.5 flex justify-between">
                      <span>{group}</span>
                      <span>{groupItems.length} item(s)</span>
                    </div>
                    <div className="divide-y divide-[var(--border-subtle)]">
                      {groupItems.map((item) => (
                        <div key={item.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-3 min-w-0">
                            <button
                              type="button"
                              onClick={() => togglePurchased(item, false)}
                              className="w-5 h-5 rounded-md border border-[var(--brand-forest)] flex items-center justify-center hover:bg-[var(--brand-forest)]/10 shrink-0"
                              aria-label={`Mark ${item.name} purchased`}
                            />
                            <CategoryBadge category={item.category} size="sm" />
                            <div className="min-w-0">
                              <div className="text-sm font-medium">{item.name}</div>
                              <div className="text-xs text-[var(--text-muted)]">
                                <span className="tabular-nums">{item.quantity} {item.unit}</span>
                                {item.source_ref ? ` • from ${item.source_ref}` : ''}
                              </div>
                            </div>
                          </div>

                          <div className="no-print flex items-center gap-2">
                            <div className="inline-flex items-center rounded-lg border border-[var(--border-subtle)] bg-[var(--bg-subtle)]">
                              <button
                                type="button"
                                disabled={item.quantity <= 0.5}
                                onClick={() => adjustItemQuantity(item, item.quantity > 1 ? -1 : -0.5)}
                                className="p-1 hover:bg-[var(--bg-hover)] rounded-l-lg disabled:opacity-40"
                                aria-label={`Decrease quantity for ${item.name}`}
                              >
                                <Minus className="w-3 h-3" />
                              </button>
                              <span className="px-1.5 text-[11px] font-semibold tabular-nums">
                                {item.quantity}
                              </span>
                              <button
                                type="button"
                                onClick={() => adjustItemQuantity(item, 1)}
                                className="p-1 hover:bg-[var(--bg-hover)] rounded-r-lg"
                                aria-label={`Increase quantity for ${item.name}`}
                              >
                                <Plus className="w-3 h-3" />
                              </button>
                            </div>
                            <span className="text-xs font-semibold tabular-nums">
                              {formatCurrency(item.estimated_price, currency)}
                            </span>
                            <button
                              type="button"
                              onClick={() => togglePurchased(item, true)}
                              className="sp-btn-primary px-2.5 py-1 text-[11px] inline-flex items-center gap-1"
                              title="Mark purchased and move straight into pantry stock"
                            >
                              <ShoppingBag className="w-3 h-3" /> Buy &amp; Stock
                            </button>
                            <button
                              type="button"
                              onClick={() => {
                                setEditingItem(item)
                                setEditQty(String(item.quantity))
                                setEditUnit(item.unit)
                                setEditPrice(String(item.estimated_price))
                                setEditCategory(item.category)
                              }}
                              className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)]"
                              aria-label={`Edit ${item.name}`}
                            >
                              <Edit3 className="w-3.5 h-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => setDeleteTarget(item)}
                              className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)] text-[var(--status-expired)]"
                              aria-label={`Delete ${item.name}`}
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))
              )}

              {purchasedItems.length > 0 && (
                <div className="sp-card p-4 opacity-90">
                  <div className="flex flex-wrap items-center justify-between gap-2 mb-2.5">
                    <div className="text-xs font-semibold uppercase tracking-wider text-[var(--text-muted)]">
                      Purchased ({purchasedItems.length})
                    </div>
                    <div className="no-print flex items-center gap-2">
                      <button
                        type="button"
                        onClick={handleStockAllPurchased}
                        className="sp-btn-primary px-2.5 py-1 text-[11px] inline-flex items-center gap-1"
                      >
                        <ShoppingBag className="w-3 h-3" /> Stock All to Pantry
                      </button>
                      <button
                        type="button"
                        onClick={handleClearPurchased}
                        className="sp-btn-secondary px-2.5 py-1 text-[11px]"
                      >
                        Clear Purchased
                      </button>
                    </div>
                  </div>
                  <div className="divide-y divide-[var(--border-subtle)]">
                    {purchasedItems.map((item) => (
                      <div key={item.id} className="py-2 flex items-center justify-between gap-2 text-sm">
                        <div className="flex items-center gap-2.5">
                          <button
                            type="button"
                            onClick={() => togglePurchased(item, false)}
                            className="w-5 h-5 rounded-md bg-[var(--status-safe)] text-white flex items-center justify-center"
                            aria-label={`Unmark ${item.name}`}
                          >
                            <Check className="w-3.5 h-3.5" />
                          </button>
                          <span className="line-through text-[var(--text-muted)]">{item.name}</span>
                          <span className="text-xs text-[var(--text-muted)] tabular-nums">
                            ({item.quantity} {item.unit})
                          </span>
                        </div>
                        <span className="text-xs tabular-nums">{formatCurrency(item.estimated_price, currency)}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="grid sm:grid-cols-2 gap-4">
              <div className="sp-card p-4">
                <h3 className="font-display text-base font-semibold mb-2">Frequently Purchased</h3>
                <div className="space-y-2 text-xs">
                  {data?.frequently_purchased.map((item) => (
                    <div key={item.id} className="flex items-center justify-between p-2 rounded-lg bg-[var(--bg-subtle)]/60">
                      <span className="font-medium">{item.name}</span>
                      <span className="tabular-nums font-semibold">{item.purchase_count}x bought</span>
                    </div>
                  ))}
                </div>
              </div>
              <div className="sp-card p-4">
                <h3 className="font-display text-base font-semibold mb-2">Recent Purchases</h3>
                <div className="space-y-2 text-xs">
                  {data?.purchase_history.map((item) => (
                    <div key={item.id} className="flex items-center justify-between p-2 rounded-lg bg-[var(--bg-subtle)]/60">
                      <div>
                        <div className="font-medium">{item.name}</div>
                        <div className="text-[11px] text-[var(--text-muted)]">{item.quantity} {item.unit}</div>
                      </div>
                      <span className="tabular-nums">{formatCurrency(item.estimated_price, currency)}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Smart Suggestions Sidebar */}
        <div className="no-print lg:col-span-4 space-y-4">
          <div className="sp-card p-4">
            <div className="flex items-center gap-2 mb-2">
              <Sparkles className="w-4 h-4 text-[var(--accent-gold)]" />
              <h2 className="font-display text-base font-semibold">Smart Grocery Suggestions</h2>
            </div>
            <p className="text-xs text-[var(--text-muted)] mb-3">
              Derived from low-stock pantry alerts and out-of-stock frequent staples.
            </p>
            {!data || data.smart_suggestions.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)] py-4 text-center">No pending restock suggestions.</p>
            ) : (
              <div className="space-y-2">
                {data.smart_suggestions.map((s, idx) => (
                  <div key={idx} className="p-3 rounded-xl bg-[var(--bg-subtle)]/70 flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <div className="text-xs font-semibold">{s.name}</div>
                      <div className="text-[11px] text-[var(--text-muted)] mt-0.5">{s.reason}</div>
                      <div className="text-[11px] font-medium mt-1 tabular-nums">
                        +{s.suggested_quantity} {s.unit} • ~{formatCurrency(s.estimated_price, currency)}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => addSuggestion(s)}
                      className="sp-btn-primary px-2.5 py-1.5 text-[11px] shrink-0"
                    >
                      Add
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {pendingItems.length > 0 && (
            <div className="sp-card p-4">
              <h2 className="font-display text-base font-semibold mb-2">Estimated Spend by Category</h2>
              <div className="space-y-1.5 text-xs">
                {Object.entries(
                  pendingItems.reduce<Record<string, number>>((acc, item) => {
                    acc[item.category] = (acc[item.category] || 0) + item.estimated_price
                    return acc
                  }, {})
                )
                  .sort((a, b) => b[1] - a[1])
                  .map(([cat, cost]) => (
                    <div key={cat} className="flex items-center justify-between px-2.5 py-1.5 rounded-lg bg-[var(--bg-subtle)]/60">
                      <span>{cat}</span>
                      <span className="font-semibold tabular-nums">{formatCurrency(cost, currency)}</span>
                    </div>
                  ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Edit Grocery Item Modal */}
      {editingItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="sp-card max-w-md w-full p-5 shadow-xl">
            <div className="flex items-center justify-between pb-2 border-b border-[var(--border-subtle)]">
              <h3 className="font-display text-lg font-semibold">Edit {editingItem.name}</h3>
              <button type="button" onClick={() => setEditingItem(null)}><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={handleSaveEdit} className="mt-4 space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold mb-1">Quantity</label>
                  <input type="number" step="0.1" min="0.1" value={editQty} onChange={(e) => setEditQty(e.target.value)} className="sp-input w-full" />
                </div>
                <div>
                  <label className="block font-semibold mb-1">Unit</label>
                  <input type="text" value={editUnit} onChange={(e) => setEditUnit(e.target.value)} className="sp-input w-full" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold mb-1">Category</label>
                  <select value={editCategory} onChange={(e) => setEditCategory(e.target.value)} className="sp-input w-full">
                    {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                  </select>
                </div>
                <div>
                  <label className="block font-semibold mb-1">Estimated Price</label>
                  <input type="number" step="0.1" min="0" value={editPrice} onChange={(e) => setEditPrice(e.target.value)} className="sp-input w-full" />
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setEditingItem(null)} className="sp-btn-secondary px-4 py-2">Cancel</button>
                <button type="submit" className="sp-btn-primary px-4 py-2">Save</button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title={`Remove ${deleteTarget?.name}?`}
        description="Removes this item from your grocery checklist."
        confirmLabel="Remove"
        destructive
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  )
}
