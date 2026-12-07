import React, { useCallback, useEffect, useRef, useState } from 'react'
import {
  Download,
  Edit3,
  LayoutGrid,
  List,
  Minus,
  Plus,
  Search,
  Trash2,
  Upload,
  X,
} from 'lucide-react'
import { CategoryBadge } from '../components/CategoryArt'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { ExpiryBadge } from '../components/ExpiryBadge'
import { SkeletonTable } from '../components/SkeletonCard'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { apiFetch, formatCurrency } from '../services/api'
import { IngredientItem } from '../types'

const STORAGE_LOCATIONS = ['Refrigerator', 'Freezer', 'Pantry shelf', 'Kitchen cabinet', 'Countertop']

const EMPTY_FORM = {
  name: '',
  category: 'Vegetables',
  quantity: '1',
  unit: 'pcs',
  min_quantity: '1',
  purchase_date: new Date().toISOString().slice(0, 10),
  expiry_date: '',
  brand: '',
  storage_location: 'Pantry shelf',
  estimated_unit_price: '0',
  image_url: '',
  notes: '',
}

export function InventoryPage({ initialSearch = '' }: { initialSearch?: string }) {
  const { user } = useAuth()
  const { showToast } = useToast()
  const currency = user?.active_household?.default_currency || user?.currency || 'USD'

  const [items, setItems] = useState<IngredientItem[]>([])
  const [categories, setCategories] = useState<string[]>([])
  const [units, setUnits] = useState<string[]>([])
  const [loading, setLoading] = useState(true)
  const [viewMode, setViewMode] = useState<'table' | 'grid'>('table')

  const [search, setSearch] = useState(initialSearch)
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [locationFilter, setLocationFilter] = useState('All')
  const [statusFilter, setStatusFilter] = useState('available')
  const [lowStockOnly, setLowStockOnly] = useState(false)
  const [sortBy, setSortBy] = useState('expiry_asc')

  // Add / Edit modal
  const [modalOpen, setModalOpen] = useState(false)
  const [editingItem, setEditingItem] = useState<IngredientItem | null>(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [duplicateCandidate, setDuplicateCandidate] = useState<IngredientItem | null>(null)
  const [mergeDuplicate, setMergeDuplicate] = useState(false)
  const [saving, setSaving] = useState(false)
  const [uploadingImg, setUploadingImg] = useState(false)

  // Delete confirmation
  const [deleteTarget, setDeleteTarget] = useState<IngredientItem | null>(null)

  // CSV Import modal
  const [csvModalOpen, setCsvModalOpen] = useState(false)
  const [csvText, setCsvText] = useState(
    'name,category,quantity,unit,min_quantity,expiry_date,storage_location,brand\nOrganic Carrots,Vegetables,6,pcs,2,2026-12-20,Refrigerator,LocalFarm'
  )
  const [csvResult, setCsvResult] = useState<{ imported_count: number; skipped_count: number; errors: string[] } | null>(
    null
  )
  const fileInputRef = useRef<HTMLInputElement>(null)

  const loadMeta = useCallback(async () => {
    try {
      const [catRes, unitRes] = await Promise.all([
        apiFetch<{ categories: { name: string }[] }>('/api/settings/categories'),
        apiFetch<{ units: { abbreviation: string }[] }>('/api/settings/units'),
      ])
      setCategories(catRes.categories.map((c) => c.name))
      setUnits(unitRes.units.map((u) => u.abbreviation))
    } catch {
      // fallback defaults
      setCategories(['Vegetables', 'Fruits', 'Dairy', 'Grains', 'Pulses', 'Meat', 'Seafood', 'Spices', 'Snacks', 'Beverages', 'Frozen foods', 'Bakery', 'Other'])
      setUnits(['pcs', 'g', 'kg', 'ml', 'l', 'tbsp', 'tsp', 'cup', 'cloves', 'slices', 'bunch', 'packs'])
    }
  }, [])

  const loadInventory = useCallback(async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({
        search,
        category: categoryFilter,
        storage_location: locationFilter,
        status: statusFilter,
        low_stock_only: String(lowStockOnly),
        sort_by: sortBy,
      })
      const res = await apiFetch<{ items: IngredientItem[] }>(`/api/inventory?${params.toString()}`)
      setItems(res.items)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load inventory', 'error')
    } finally {
      setLoading(false)
    }
  }, [search, categoryFilter, locationFilter, statusFilter, lowStockOnly, sortBy, showToast])

  useEffect(() => {
    loadMeta()
  }, [loadMeta])

  useEffect(() => {
    loadInventory()
  }, [loadInventory])

  useEffect(() => {
    if (initialSearch) setSearch(initialSearch)
  }, [initialSearch])

  const openAddModal = () => {
    setEditingItem(null)
    setForm(EMPTY_FORM)
    setDuplicateCandidate(null)
    setMergeDuplicate(false)
    setModalOpen(true)
  }

  const openEditModal = (item: IngredientItem) => {
    setEditingItem(item)
    setForm({
      name: item.name,
      category: item.category,
      quantity: String(item.quantity),
      unit: item.unit,
      min_quantity: String(item.min_quantity),
      purchase_date: item.purchase_date || '',
      expiry_date: item.expiry_date || '',
      brand: item.brand || '',
      storage_location: item.storage_location,
      estimated_unit_price: String(item.estimated_unit_price || 0),
      image_url: item.image_url || '',
      notes: item.notes || '',
    })
    setDuplicateCandidate(null)
    setMergeDuplicate(false)
    setModalOpen(true)
  }

  const checkDuplicateName = async (name: string, unit: string) => {
    if (editingItem || name.trim().length < 2) {
      setDuplicateCandidate(null)
      return
    }
    try {
      const res = await apiFetch<{ duplicate: IngredientItem | null }>(
        `/api/inventory/check-duplicate?name=${encodeURIComponent(name)}&unit=${encodeURIComponent(unit)}`,
        { method: 'POST' }
      )
      setDuplicateCandidate(res.duplicate)
    } catch {
      setDuplicateCandidate(null)
    }
  }

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadingImg(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      const res = await apiFetch<{ image_url: string }>('/api/inventory/upload-image', {
        method: 'POST',
        body: fd,
      })
      setForm((prev) => ({ ...prev, image_url: res.image_url }))
      showToast('Ingredient image uploaded.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Image upload failed', 'error')
    } finally {
      setUploadingImg(false)
    }
  }

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault()
    const qty = Number(form.quantity)
    const minQty = Number(form.min_quantity)
    const unitPrice = Number(form.estimated_unit_price || 0)
    if (!Number.isFinite(qty) || (editingItem ? qty < 0 : qty <= 0)) {
      showToast('Please enter a valid positive quantity.', 'error')
      return
    }
    setSaving(true)
    try {
      const payload = {
        name: form.name.trim(),
        category: form.category,
        quantity: qty,
        unit: form.unit,
        min_quantity: Number.isFinite(minQty) && minQty >= 0 ? minQty : 1,
        purchase_date: form.purchase_date || null,
        expiry_date: form.expiry_date || null,
        brand: form.brand.trim(),
        storage_location: form.storage_location,
        estimated_unit_price: Number.isFinite(unitPrice) && unitPrice >= 0 ? unitPrice : 0,
        image_url: form.image_url,
        notes: form.notes.trim(),
        merge_duplicate: mergeDuplicate,
      }
      if (editingItem) {
        await apiFetch(`/api/inventory/${editingItem.id}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        })
        showToast(`Updated ${payload.name}.`)
      } else {
        await apiFetch('/api/inventory', {
          method: 'POST',
          body: JSON.stringify(payload),
        })
        showToast(`Added ${payload.name} to pantry.`)
      }
      setModalOpen(false)
      loadInventory()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save ingredient', 'error')
    } finally {
      setSaving(false)
    }
  }

  const adjustQuantity = async (item: IngredientItem, delta: number) => {
    const nextQty = Math.max(0, Number((item.quantity + delta).toFixed(2)))
    try {
      await apiFetch(`/api/inventory/${item.id}`, {
        method: 'PATCH',
        body: JSON.stringify({ quantity: nextQty }),
      })
      showToast(`${item.name}: ${nextQty} ${item.unit}`)
      loadInventory()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to update quantity', 'error')
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    try {
      await apiFetch(`/api/inventory/${deleteTarget.id}`, { method: 'DELETE' })
      showToast(`Deleted ${deleteTarget.name}.`)
      setDeleteTarget(null)
      loadInventory()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  const handleExportCsv = async () => {
    try {
      const csv = await apiFetch<string>('/api/inventory/export/csv')
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'smartpantry_inventory.csv'
      a.click()
      URL.revokeObjectURL(url)
      showToast('Exported pantry inventory CSV.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Export failed', 'error')
    }
  }

  const handleDownloadTemplate = async () => {
    try {
      const csv = await apiFetch<string>('/api/inventory/template/csv')
      const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'smartpantry_template.csv'
      a.click()
      URL.revokeObjectURL(url)
      showToast('Downloaded CSV import template.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Template download failed', 'error')
    }
  }

  const handleImportCsv = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const res = await apiFetch<{ imported_count: number; skipped_count: number; errors: string[] }>(
        '/api/inventory/import/csv',
        { method: 'POST', body: JSON.stringify({ csv_text: csvText }) }
      )
      setCsvResult(res)
      if (res.imported_count > 0) {
        showToast(`Imported ${res.imported_count} ingredients.`)
        loadInventory()
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'CSV import failed', 'error')
    }
  }

  const handleBulkRestockLow = async () => {
    try {
      const res = await apiFetch<{ message: string }>('/api/inventory/restock-low-to-grocery', {
        method: 'POST',
      })
      showToast(res.message)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Bulk restock failed', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Smart Pantry Inventory</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Track quantities, storage zones, expiry dates, brands, and unit values across your household.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={handleBulkRestockLow} className="sp-btn-secondary px-3 py-2 text-xs">
            Restock Low Items
          </button>
          <button type="button" onClick={handleExportCsv} className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5">
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>
          <button
            type="button"
            onClick={() => {
              setCsvResult(null)
              setCsvModalOpen(true)
            }}
            className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5"
          >
            <Upload className="w-3.5 h-3.5" /> Import CSV
          </button>
          <button type="button" onClick={openAddModal} className="sp-btn-primary px-4 py-2 text-sm inline-flex items-center gap-1.5">
            <Plus className="w-4 h-4" /> Add Ingredient
          </button>
        </div>
      </div>

      {/* Storage Zone Quick Filter Chips */}
      {!loading && items.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5">
          {STORAGE_LOCATIONS.map((loc) => {
            const count = items.filter((i) => i.storage_location === loc).length
            const active = locationFilter === loc
            return (
              <button
                key={loc}
                type="button"
                onClick={() => setLocationFilter(active ? 'All' : loc)}
                className={`sp-card px-3 py-2 text-left transition-colors ${
                  active ? 'border-[var(--brand-forest)] bg-[var(--bg-subtle)]' : ''
                }`}
              >
                <div className="text-[11px] text-[var(--text-muted)] truncate">{loc}</div>
                <div className="font-display text-lg font-semibold tabular-nums">{count}</div>
              </button>
            )
          })}
        </div>
      )}

      {/* Filters Bar */}
      <div className="sp-card p-3.5 flex flex-wrap items-center gap-2.5">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-[var(--text-muted)]" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search ingredient, brand, or notes..."
            className="sp-input w-full pl-9 pr-8"
          />
          {search && (
            <button
              type="button"
              onClick={() => setSearch('')}
              className="absolute right-2.5 top-2.5 text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              aria-label="Clear inventory search"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="sp-input" aria-label="Filter by category">
          <option value="All">All Categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>

        <select value={locationFilter} onChange={(e) => setLocationFilter(e.target.value)} className="sp-input" aria-label="Filter by storage location">
          <option value="All">All Locations</option>
          {STORAGE_LOCATIONS.map((loc) => (
            <option key={loc} value={loc}>{loc}</option>
          ))}
        </select>

        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="sp-input" aria-label="Filter by status">
          <option value="available">Available</option>
          <option value="consumed">Consumed</option>
          <option value="discarded">Discarded</option>
          <option value="donated">Donated</option>
          <option value="All">All Statuses</option>
        </select>

        <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="sp-input" aria-label="Sort inventory">
          <option value="expiry_asc">Sort: Expiry (Soonest)</option>
          <option value="expiry_desc">Sort: Expiry (Latest)</option>
          <option value="quantity_asc">Sort: Quantity (Low → High)</option>
          <option value="quantity_desc">Sort: Quantity (High → Low)</option>
          <option value="name_asc">Sort: Name (A → Z)</option>
          <option value="recent">Sort: Recently Updated</option>
        </select>

        <button
          type="button"
          onClick={() => setLowStockOnly((v) => !v)}
          className={`px-3 py-2 rounded-xl text-xs font-semibold border transition-colors ${
            lowStockOnly
              ? 'bg-[var(--accent-terracotta)] text-[#FFFCF6] border-[var(--accent-terracotta)]'
              : 'bg-[var(--bg-subtle)] border-[var(--border-subtle)]'
          }`}
        >
          Low Stock Only
        </button>

        <div className="inline-flex rounded-xl bg-[var(--bg-subtle)] p-1 border border-[var(--border-subtle)]">
          <button
            type="button"
            onClick={() => setViewMode('table')}
            className={`p-1.5 rounded-lg ${viewMode === 'table' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : ''}`}
            aria-label="Table view"
          >
            <List className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setViewMode('grid')}
            className={`p-1.5 rounded-lg ${viewMode === 'grid' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : ''}`}
            aria-label="Grid view"
          >
            <LayoutGrid className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Inventory Content */}
      {loading ? (
        <SkeletonTable rows={6} />
      ) : items.length === 0 ? (
        <div className="sp-card p-10 text-center">
          <p className="font-display text-lg font-semibold">No ingredients match your filters</p>
          <p className="text-sm text-[var(--text-muted)] mt-1">Add ingredients manually or import from CSV.</p>
          <button type="button" onClick={openAddModal} className="sp-btn-primary px-4 py-2 text-sm mt-4 inline-flex items-center gap-1.5">
            <Plus className="w-4 h-4" /> Add First Ingredient
          </button>
        </div>
      ) : viewMode === 'table' ? (
        <div className="sp-card overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="border-b border-[var(--border-subtle)] text-xs uppercase tracking-wider text-[var(--text-muted)] bg-[var(--bg-subtle)]/50">
                <th className="py-3 px-4 font-semibold">Ingredient</th>
                <th className="py-3 px-3 font-semibold">Category</th>
                <th className="py-3 px-3 font-semibold">Quantity</th>
                <th className="py-3 px-3 font-semibold">Storage</th>
                <th className="py-3 px-3 font-semibold">Expiry Status</th>
                <th className="py-3 px-3 font-semibold">Est. Value</th>
                <th className="py-3 px-4 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--border-subtle)]">
              {items.map((item) => (
                <tr key={item.id} className="hover:bg-[var(--bg-subtle)]/40 transition-colors">
                  <td className="py-2.5 px-4">
                    <div className="flex items-center gap-3">
                      {item.image_url ? (
                        <img
                          src={item.image_url}
                          alt={item.name}
                          className="w-9 h-9 rounded-xl object-cover border border-[var(--border-subtle)]"
                        />
                      ) : (
                        <CategoryBadge category={item.category} />
                      )}
                      <div>
                        <div className="font-semibold flex items-center gap-2">
                          {item.name}
                          {item.is_low_stock && (
                            <span
                              className="text-[10px] font-bold px-2 py-0.5 rounded-full"
                              style={{ backgroundColor: 'rgba(212, 172, 99, 0.25)', color: 'var(--status-upcoming)' }}
                            >
                              LOW
                            </span>
                          )}
                        </div>
                        <div className="text-xs text-[var(--text-muted)]">
                          {item.brand ? `${item.brand}` : 'Unbranded'}
                          {item.notes ? ` • ${item.notes}` : ''}
                        </div>
                      </div>
                    </div>
                  </td>
                  <td className="py-2.5 px-3 text-xs">{item.category}</td>
                  <td className="py-2.5 px-3">
                    <div className="inline-flex items-center gap-1.5 bg-[var(--bg-subtle)] rounded-lg px-1.5 py-1">
                      <button
                        type="button"
                        onClick={() => adjustQuantity(item, -1)}
                        className="p-0.5 rounded hover:bg-[var(--bg-hover)]"
                        aria-label={`Decrease ${item.name} quantity`}
                      >
                        <Minus className="w-3.5 h-3.5" />
                      </button>
                      <span className="font-semibold tabular-nums min-w-[54px] text-center text-xs">
                        {item.quantity} {item.unit}
                      </span>
                      <button
                        type="button"
                        onClick={() => adjustQuantity(item, 1)}
                        className="p-0.5 rounded hover:bg-[var(--bg-hover)]"
                        aria-label={`Increase ${item.name} quantity`}
                      >
                        <Plus className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                  <td className="py-2.5 px-3 text-xs text-[var(--text-muted)]">{item.storage_location}</td>
                  <td className="py-2.5 px-3">
                    <ExpiryBadge info={item.expiry_info} />
                    {item.expiry_date && (
                      <div className="text-[11px] text-[var(--text-muted)] mt-0.5 tabular-nums">{item.expiry_date}</div>
                    )}
                  </td>
                  <td className="py-2.5 px-3 text-xs tabular-nums">
                    {formatCurrency(item.estimated_total_value, currency)}
                  </td>
                  <td className="py-2.5 px-4 text-right">
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => openEditModal(item)}
                        className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)]"
                        aria-label={`Edit ${item.name}`}
                      >
                        <Edit3 className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setDeleteTarget(item)}
                        className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)] text-[var(--status-expired)]"
                        aria-label={`Delete ${item.name}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3.5">
          {items.map((item) => (
            <div key={item.id} className="sp-card sp-card-interactive p-4 flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2.5 min-w-0">
                    {item.image_url ? (
                      <img src={item.image_url} alt={item.name} className="w-10 h-10 rounded-xl object-cover" />
                    ) : (
                      <CategoryBadge category={item.category} />
                    )}
                    <div className="min-w-0">
                      <h3 className="font-semibold text-sm truncate">{item.name}</h3>
                      <p className="text-xs text-[var(--text-muted)] truncate">{item.category} • {item.storage_location}</p>
                    </div>
                  </div>
                  <ExpiryBadge info={item.expiry_info} />
                </div>
                {item.notes && <p className="text-xs text-[var(--text-muted)] mt-2.5 line-clamp-2">{item.notes}</p>}
              </div>

              <div className="mt-4 pt-3 border-t border-[var(--border-subtle)] flex items-center justify-between">
                <div className="inline-flex items-center gap-1.5 bg-[var(--bg-subtle)] rounded-lg px-2 py-1 text-xs font-semibold tabular-nums">
                  <button type="button" onClick={() => adjustQuantity(item, -1)} aria-label="Decrease">
                    <Minus className="w-3.5 h-3.5" />
                  </button>
                  <span>{item.quantity} {item.unit}</span>
                  <button type="button" onClick={() => adjustQuantity(item, 1)} aria-label="Increase">
                    <Plus className="w-3.5 h-3.5" />
                  </button>
                </div>
                <div className="flex items-center gap-1">
                  <button type="button" onClick={() => openEditModal(item)} className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)]">
                    <Edit3 className="w-4 h-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(item)}
                    className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)] text-[var(--status-expired)]"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Add/Edit Ingredient Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-[2px] p-4 overflow-y-auto">
          <div className="sp-card max-w-2xl w-full p-5 sm:p-6 shadow-2xl my-8">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--border-subtle)]">
              <h2 className="font-display text-xl font-semibold">
                {editingItem ? `Edit ${editingItem.name}` : 'Add Pantry Ingredient'}
              </h2>
              <button type="button" onClick={() => setModalOpen(false)} className="p-1 rounded-lg hover:bg-[var(--bg-subtle)]">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSave} className="mt-4 space-y-3.5">
              {duplicateCandidate && (
                <div
                  className="p-3 rounded-xl border text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                  style={{
                    backgroundColor: 'rgba(212, 172, 99, 0.16)',
                    borderColor: 'var(--accent-gold)',
                  }}
                >
                  <span>
                    Possible duplicate detected: <strong>{duplicateCandidate.name}</strong> ({duplicateCandidate.quantity}{' '}
                    {duplicateCandidate.unit} in {duplicateCandidate.storage_location}).
                  </span>
                  <label className="inline-flex items-center gap-1.5 font-semibold cursor-pointer shrink-0">
                    <input
                      type="checkbox"
                      checked={mergeDuplicate}
                      onChange={(e) => setMergeDuplicate(e.target.checked)}
                    />
                    Merge quantities
                  </label>
                </div>
              )}

              <div className="grid sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Ingredient Name *</label>
                  <input
                    type="text"
                    required
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    onBlur={() => checkDuplicateName(form.name, form.unit)}
                    placeholder="e.g. Roma Tomatoes"
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Category *</label>
                  <select
                    value={form.category}
                    onChange={(e) => setForm({ ...form, category: e.target.value })}
                    className="sp-input w-full"
                  >
                    {categories.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Quantity *</label>
                  <input
                    type="number"
                    step="0.01"
                    min={editingItem ? '0' : '0.01'}
                    required
                    value={form.quantity}
                    onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Unit *</label>
                  <select
                    value={form.unit}
                    onChange={(e) => {
                      setForm({ ...form, unit: e.target.value })
                      checkDuplicateName(form.name, e.target.value)
                    }}
                    className="sp-input w-full"
                  >
                    {units.map((u) => (
                      <option key={u} value={u}>{u}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Low-Stock Min</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.min_quantity}
                    onChange={(e) => setForm({ ...form, min_quantity: e.target.value })}
                    className="sp-input w-full"
                  />
                </div>
              </div>

              <div className="grid sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Purchase Date</label>
                  <input
                    type="date"
                    value={form.purchase_date}
                    onChange={(e) => setForm({ ...form, purchase_date: e.target.value })}
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Expiry Date</label>
                  <input
                    type="date"
                    value={form.expiry_date}
                    onChange={(e) => setForm({ ...form, expiry_date: e.target.value })}
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Storage Location</label>
                  <select
                    value={form.storage_location}
                    onChange={(e) => setForm({ ...form, storage_location: e.target.value })}
                    className="sp-input w-full"
                  >
                    {STORAGE_LOCATIONS.map((loc) => (
                      <option key={loc} value={loc}>{loc}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-semibold mb-1">Brand</label>
                  <input
                    type="text"
                    value={form.brand}
                    onChange={(e) => setForm({ ...form, brand: e.target.value })}
                    placeholder="Optional brand"
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Unit Price ({currency})</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0"
                    value={form.estimated_unit_price}
                    onChange={(e) => setForm({ ...form, estimated_unit_price: e.target.value })}
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold mb-1">Ingredient Photo</label>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={handleImageUpload}
                    className="hidden"
                  />
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    disabled={uploadingImg}
                    className="sp-btn-secondary w-full py-2 px-3 text-xs inline-flex items-center justify-center gap-1.5"
                  >
                    <Upload className="w-3.5 h-3.5" />
                    {uploadingImg ? 'Uploading...' : form.image_url ? 'Change Image' : 'Upload Image'}
                  </button>
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold mb-1">Notes</label>
                <textarea
                  rows={2}
                  value={form.notes}
                  onChange={(e) => setForm({ ...form, notes: e.target.value })}
                  placeholder="Storage tip, ripeness note, or meal intent..."
                  className="sp-input w-full"
                />
              </div>

              <div className="flex justify-end gap-2.5 pt-2">
                <button type="button" onClick={() => setModalOpen(false)} className="sp-btn-secondary px-4 py-2 text-sm">
                  Cancel
                </button>
                <button type="submit" disabled={saving} className="sp-btn-primary px-5 py-2 text-sm">
                  {saving ? 'Saving...' : editingItem ? 'Save Changes' : 'Add to Pantry'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CSV Import Modal */}
      {csvModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-[2px] p-4">
          <div className="sp-card max-w-xl w-full p-5 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--border-subtle)]">
              <h2 className="font-display text-lg font-semibold">Import Pantry Ingredients from CSV</h2>
              <button type="button" onClick={() => setCsvModalOpen(false)}>
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleImportCsv} className="mt-3 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p className="text-xs text-[var(--text-muted)]">
                  Paste CSV rows with headers: <code>name,category,quantity,unit,min_quantity,expiry_date,storage_location,brand</code>
                </p>
                <button
                  type="button"
                  onClick={handleDownloadTemplate}
                  className="sp-btn-secondary px-2.5 py-1 text-[11px] inline-flex items-center gap-1"
                >
                  <Download className="w-3 h-3" /> Download Template
                </button>
              </div>
              <input
                type="file"
                accept=".csv,text/csv"
                onChange={(e) => {
                  const f = e.target.files?.[0]
                  if (f) f.text().then(setCsvText)
                }}
                className="text-xs"
              />
              <textarea
                rows={6}
                value={csvText}
                onChange={(e) => setCsvText(e.target.value)}
                className="sp-input w-full font-mono text-xs"
              />
              {csvResult && (
                <div className="p-3 rounded-xl bg-[var(--bg-subtle)] text-xs space-y-1">
                  <div>
                    Imported: <strong>{csvResult.imported_count}</strong> • Skipped: <strong>{csvResult.skipped_count}</strong>
                  </div>
                  {csvResult.errors.map((err, idx) => (
                    <div key={idx} className="text-[var(--status-expired)]">{err}</div>
                  ))}
                </div>
              )}
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setCsvModalOpen(false)} className="sp-btn-secondary px-4 py-2 text-xs">
                  Close
                </button>
                <button type="submit" className="sp-btn-primary px-4 py-2 text-xs">
                  Validate &amp; Import
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title={`Delete ${deleteTarget?.name}?`}
        description="This permanently removes the ingredient record from your pantry inventory. To log food waste instead, use Expiry Tracker -> Discard."
        confirmLabel="Delete Ingredient"
        destructive
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  )
}
