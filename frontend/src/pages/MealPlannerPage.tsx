import React, { useCallback, useEffect, useState } from 'react'
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Copy,
  Download,
  Edit3,
  Plus,
  ShoppingCart,
  Sparkles,
  Trash2,
  X,
} from 'lucide-react'
import { useToast } from '../context/ToastContext'
import { apiFetch } from '../services/api'
import { MealPlanItem, RecipeMatch } from '../types'

interface MealPlanResponse {
  week_start: string
  week_end: string
  days: { date: string; day_of_week: string }[]
  plans: MealPlanItem[]
}

interface GroceryRequirementsResponse {
  available_ingredients: {
    ingredient_name: string
    required_quantity: number
    available_quantity: number
    unit: string
    recipes: string[]
  }[]
  missing_ingredients: {
    ingredient_name: string
    required_quantity: number
    available_quantity: number
    missing_quantity: number
    unit: string
    recipes: string[]
  }[]
}

const MEAL_SLOTS: { key: MealPlanItem['meal_slot']; label: string }[] = [
  { key: 'breakfast', label: 'Breakfast' },
  { key: 'lunch', label: 'Lunch' },
  { key: 'snacks', label: 'Snacks' },
  { key: 'dinner', label: 'Dinner' },
]

function addDaysIso(isoDate: string, days: number): string {
  const d = new Date(`${isoDate}T00:00:00`)
  d.setDate(d.getDate() + days)
  return d.toISOString().slice(0, 10)
}

export function MealPlannerPage() {
  const { showToast } = useToast()
  const [weekStart, setWeekStart] = useState<string>(() => {
    const now = new Date()
    const day = now.getDay()
    const diff = (day === 0 ? -6 : 1) - day
    now.setDate(now.getDate() + diff)
    return now.toISOString().slice(0, 10)
  })

  const [data, setData] = useState<MealPlanResponse | null>(null)
  const [reqs, setReqs] = useState<GroceryRequirementsResponse | null>(null)
  const [suggestions, setSuggestions] = useState<RecipeMatch[]>([])
  const [allRecipes, setAllRecipes] = useState<RecipeMatch[]>([])
  const [loading, setLoading] = useState(true)

  // Assign / Edit Modal
  const [modalOpen, setModalOpen] = useState(false)
  const [editingPlan, setEditingPlan] = useState<MealPlanItem | null>(null)
  const [formDate, setFormDate] = useState('')
  const [formSlot, setFormSlot] = useState<MealPlanItem['meal_slot']>('dinner')
  const [formRecipeId, setFormRecipeId] = useState<string>('')
  const [formCustomName, setFormCustomName] = useState('')
  const [formServings, setFormServings] = useState('2')
  const [formNotes, setFormNotes] = useState('')

  const loadPlanner = useCallback(async () => {
    setLoading(true)
    try {
      const [planRes, reqRes, sugRes, recRes] = await Promise.all([
        apiFetch<MealPlanResponse>(`/api/meal-plans?week_start=${weekStart}`),
        apiFetch<GroceryRequirementsResponse>(`/api/meal-plans/grocery-requirements?week_start=${weekStart}`),
        apiFetch<{ suggestions: RecipeMatch[] }>('/api/meal-plans/suggestions'),
        apiFetch<{ recipes: RecipeMatch[] }>('/api/recipes'),
      ])
      setData(planRes)
      setReqs(reqRes)
      setSuggestions(sugRes.suggestions)
      setAllRecipes(recRes.recipes)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load meal planner', 'error')
    } finally {
      setLoading(false)
    }
  }, [weekStart, showToast])

  useEffect(() => {
    loadPlanner()
  }, [loadPlanner])

  const openAssignModal = (dateStr: string, slot: MealPlanItem['meal_slot'], existing?: MealPlanItem) => {
    if (existing) {
      setEditingPlan(existing)
      setFormDate(existing.plan_date)
      setFormSlot(existing.meal_slot)
      setFormRecipeId(existing.recipe_id ? String(existing.recipe_id) : '')
      setFormCustomName(existing.custom_meal_name || '')
      setFormServings(String(existing.servings))
      setFormNotes(existing.notes || '')
    } else {
      setEditingPlan(null)
      setFormDate(dateStr)
      setFormSlot(slot)
      setFormRecipeId(allRecipes[0] ? String(allRecipes[0].id) : '')
      setFormCustomName('')
      setFormServings('2')
      setFormNotes('')
    }
    setModalOpen(true)
  }

  const handleSaveMeal = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const payload = {
        plan_date: formDate,
        meal_slot: formSlot,
        recipe_id: formRecipeId ? Number(formRecipeId) : null,
        custom_meal_name: formRecipeId ? '' : formCustomName,
        servings: Math.max(1, Number(formServings) || 2),
        notes: formNotes,
      }
      if (editingPlan) {
        await apiFetch(`/api/meal-plans/${editingPlan.id}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        })
        showToast('Updated planned meal.')
      } else {
        await apiFetch('/api/meal-plans', {
          method: 'POST',
          body: JSON.stringify(payload),
        })
        showToast('Added meal to weekly plan.')
      }
      setModalOpen(false)
      loadPlanner()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save meal plan', 'error')
    }
  }

  const handleToggleComplete = async (plan: MealPlanItem) => {
    try {
      await apiFetch(`/api/meal-plans/${plan.id}`, {
        method: 'PATCH',
        body: JSON.stringify({
          completed: !plan.completed,
          deduct_inventory: !plan.completed && Boolean(plan.recipe_id),
        }),
      })
      showToast(
        !plan.completed
          ? `Marked ${plan.recipe_title} completed & updated pantry stock.`
          : `Reopened ${plan.recipe_title}.`
      )
      loadPlanner()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not update meal status', 'error')
    }
  }

  const handleDeletePlan = async (planId: number) => {
    try {
      await apiFetch(`/api/meal-plans/${planId}`, { method: 'DELETE' })
      showToast('Removed planned meal.')
      loadPlanner()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  const handleDuplicateToNextWeek = async () => {
    const nextMonday = addDaysIso(weekStart, 7)
    try {
      const res = await apiFetch<{ message: string }>('/api/meal-plans/duplicate-week', {
        method: 'POST',
        body: JSON.stringify({
          source_week_start: weekStart,
          target_week_start: nextMonday,
        }),
      })
      showToast(res.message)
      setWeekStart(nextMonday)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Duplication failed', 'error')
    }
  }

  const handleSyncMissingToGrocery = async () => {
    try {
      const res = await apiFetch<{ message: string }>(
        `/api/meal-plans/sync-missing-to-grocery?week_start=${weekStart}`,
        { method: 'POST' }
      )
      showToast(res.message)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to sync groceries', 'error')
    }
  }

  const handleCopyDayToNext = async (sourceDate: string) => {
    const targetDate = addDaysIso(sourceDate, 1)
    try {
      const res = await apiFetch<{ message: string }>(
        `/api/meal-plans/copy-day?source_date=${sourceDate}&target_date=${targetDate}`,
        { method: 'POST' }
      )
      showToast(res.message)
      loadPlanner()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Copy day failed', 'error')
    }
  }

  const handleExportIcs = async () => {
    try {
      const ics = await apiFetch<string>(`/api/meal-plans/export/ics?week_start=${weekStart}`)
      const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8;' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `smartpantry_meals_${weekStart}.ics`
      a.click()
      URL.revokeObjectURL(url)
      showToast('Exported weekly meal schedule (.ics).')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Calendar export failed', 'error')
    }
  }

  const handleClearWeek = async () => {
    try {
      const res = await apiFetch<{ message: string }>(`/api/meal-plans/clear-week?week_start=${weekStart}`, {
        method: 'DELETE',
      })
      showToast(res.message)
      loadPlanner()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Clear week failed', 'error')
    }
  }

  const handleAutoFillDinners = async () => {
    try {
      const res = await apiFetch<{ message: string }>(
        `/api/meal-plans/auto-fill?week_start=${weekStart}&meal_slot=dinner`,
        { method: 'POST' }
      )
      showToast(res.message)
      loadPlanner()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Auto-fill failed', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Weekly Meal Planner</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Monday–Sunday meal grid connected directly to pantry stock and grocery requirements.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-1 sp-card px-2 py-1">
            <button
              type="button"
              onClick={() => setWeekStart(addDaysIso(weekStart, -7))}
              className="p-1 rounded-lg hover:bg-[var(--bg-subtle)]"
              aria-label="Previous week"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-xs font-semibold px-2 tabular-nums">
              {data?.week_start || weekStart} → {data?.week_end || addDaysIso(weekStart, 6)}
            </span>
            <button
              type="button"
              onClick={() => setWeekStart(addDaysIso(weekStart, 7))}
              className="p-1 rounded-lg hover:bg-[var(--bg-subtle)]"
              aria-label="Next week"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>

          <button
            type="button"
            onClick={handleAutoFillDinners}
            className="sp-btn-primary px-3 py-2 text-xs inline-flex items-center gap-1.5"
          >
            <Sparkles className="w-3.5 h-3.5" /> Auto-Fill Dinners
          </button>
          <button
            type="button"
            onClick={handleExportIcs}
            className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" /> Export .ics
          </button>
          <button
            type="button"
            onClick={handleDuplicateToNextWeek}
            className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5"
          >
            <Copy className="w-3.5 h-3.5" /> Duplicate to Next Week
          </button>
          <button
            type="button"
            onClick={handleClearWeek}
            className="sp-btn-secondary px-3 py-2 text-xs inline-flex items-center gap-1.5 text-[var(--status-expired)]"
          >
            <Trash2 className="w-3.5 h-3.5" /> Clear Pending
          </button>
        </div>
      </div>

      {/* Weekly Summary Pills */}
      {data && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="sp-card p-3">
            <div className="text-[11px] text-[var(--text-muted)]">Planned Meals</div>
            <div className="font-display text-xl font-semibold tabular-nums">{data.plans.length}</div>
          </div>
          <div className="sp-card p-3">
            <div className="text-[11px] text-[var(--text-muted)]">Completed</div>
            <div className="font-display text-xl font-semibold tabular-nums text-[var(--status-safe)]">
              {data.plans.filter((p) => p.completed).length} / {data.plans.length}
            </div>
          </div>
          <div className="sp-card p-3">
            <div className="text-[11px] text-[var(--text-muted)]">Total Servings</div>
            <div className="font-display text-xl font-semibold tabular-nums">
              {data.plans.reduce((acc, p) => acc + p.servings, 0)}
            </div>
          </div>
          <div className="sp-card p-3">
            <div className="text-[11px] text-[var(--text-muted)]">Est. Cooking Time</div>
            <div className="font-display text-xl font-semibold tabular-nums">
              {data.plans.reduce((acc, p) => acc + p.total_time_minutes, 0)} min
            </div>
          </div>
        </div>
      )}

      {/* Monday - Sunday Grid */}
      {loading ? (
        <div className="sp-card p-10 text-center text-sm text-[var(--text-muted)]">Loading weekly meal plan...</div>
      ) : (
        <div className="grid sm:grid-cols-2 xl:grid-cols-7 gap-3">
          {data?.days.map((day) => {
            const hasDayPlans = data.plans.some((p) => p.plan_date === day.date)
            return (
            <div key={day.date} className="sp-card p-3 flex flex-col gap-2.5">
              <div className="pb-2 border-b border-[var(--border-subtle)] flex items-start justify-between gap-1">
                <div>
                  <div className="font-display font-semibold text-sm">{day.day_of_week}</div>
                  <div className="text-[11px] text-[var(--text-muted)] tabular-nums">{day.date}</div>
                </div>
                {hasDayPlans && (
                  <button
                    type="button"
                    onClick={() => handleCopyDayToNext(day.date)}
                    title="Copy this day's meals to the next day"
                    className="p-1 rounded-lg hover:bg-[var(--bg-subtle)] text-[var(--text-muted)]"
                    aria-label={`Copy ${day.day_of_week} meals to next day`}
                  >
                    <Copy className="w-3 h-3" />
                  </button>
                )}
              </div>

              {MEAL_SLOTS.map((slot) => {
                const slotPlans = data.plans.filter((p) => p.plan_date === day.date && p.meal_slot === slot.key)
                return (
                  <div key={slot.key} className="rounded-xl bg-[var(--bg-subtle)]/55 p-2 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-[var(--text-muted)]">
                        {slot.label}
                      </span>
                      <button
                        type="button"
                        onClick={() => openAssignModal(day.date, slot.key)}
                        className="p-0.5 rounded hover:bg-[var(--bg-hover)] text-[var(--brand-forest)]"
                        aria-label={`Add ${slot.label} on ${day.day_of_week}`}
                      >
                        <Plus className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    {slotPlans.map((plan) => (
                      <div
                        key={plan.id}
                        className={`p-2 rounded-lg bg-[var(--bg-surface)] border border-[var(--border-subtle)] text-xs ${
                          plan.completed ? 'opacity-70' : ''
                        }`}
                      >
                        <div className="font-semibold leading-snug">{plan.recipe_title}</div>
                        <div className="text-[11px] text-[var(--text-muted)] mt-0.5">
                          {plan.servings} servings • {plan.recipe_cuisine}
                        </div>
                        <div className="flex items-center justify-between gap-1 mt-2 pt-1.5 border-t border-[var(--border-subtle)]">
                          <button
                            type="button"
                            onClick={() => handleToggleComplete(plan)}
                            className={`inline-flex items-center gap-1 text-[10px] font-semibold px-1.5 py-0.5 rounded ${
                              plan.completed
                                ? 'bg-[var(--status-safe)] text-white'
                                : 'bg-[var(--bg-subtle)] hover:bg-[var(--bg-hover)]'
                            }`}
                          >
                            <Check className="w-3 h-3" /> {plan.completed ? 'Cooked' : 'Done'}
                          </button>
                          <div className="flex items-center gap-1">
                            <button
                              type="button"
                              onClick={() => openAssignModal(day.date, slot.key, plan)}
                              className="p-1 rounded hover:bg-[var(--bg-subtle)]"
                              aria-label="Edit planned meal"
                            >
                              <Edit3 className="w-3 h-3" />
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDeletePlan(plan.id)}
                              className="p-1 rounded hover:bg-[var(--bg-subtle)] text-[var(--status-expired)]"
                              aria-label="Delete planned meal"
                            >
                              <Trash2 className="w-3 h-3" />
                            </button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )
              })}
            </div>
            )
          })}
        </div>
      )}

      {/* Weekly Grocery Gap + Smart Suggestions */}
      <div className="grid lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 sp-card p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div>
              <h2 className="font-display text-lg font-semibold">Weekly Grocery Requirements</h2>
              <p className="text-xs text-[var(--text-muted)]">
                Compares pending meals this week against current pantry stock.
              </p>
            </div>
            {reqs && reqs.missing_ingredients.length > 0 && (
              <button
                type="button"
                onClick={handleSyncMissingToGrocery}
                className="sp-btn-primary px-3.5 py-2 text-xs inline-flex items-center gap-1.5"
              >
                <ShoppingCart className="w-3.5 h-3.5" /> Add {reqs.missing_ingredients.length} Missing to Grocery List
              </button>
            )}
          </div>

          <div className="grid sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-[var(--bg-subtle)]/60">
              <div className="font-semibold text-[var(--status-safe)] mb-2">
                Already Available ({reqs?.available_ingredients.length ?? 0})
              </div>
              {reqs?.available_ingredients.length === 0 ? (
                <p className="text-[var(--text-muted)]">Plan recipes to see matched stock.</p>
              ) : (
                <ul className="space-y-1.5">
                  {reqs?.available_ingredients.map((a, idx) => (
                    <li key={idx} className="flex justify-between">
                      <span>{a.ingredient_name}</span>
                      <span className="tabular-nums font-medium">{a.required_quantity} {a.unit}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="p-3 rounded-xl bg-[var(--bg-subtle)]/60">
              <div className="font-semibold text-[var(--accent-terracotta)] mb-2">
                Missing for Week ({reqs?.missing_ingredients.length ?? 0})
              </div>
              {reqs?.missing_ingredients.length === 0 ? (
                <p className="text-[var(--text-muted)]">Nothing missing for your planned meals!</p>
              ) : (
                <ul className="space-y-1.5">
                  {reqs?.missing_ingredients.map((m, idx) => (
                    <li key={idx} className="flex justify-between">
                      <span>{m.ingredient_name}</span>
                      <span className="tabular-nums font-semibold text-[var(--accent-terracotta)]">
                        Buy {m.missing_quantity} {m.unit}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>

        <div className="lg:col-span-5 sp-card p-4 sm:p-5">
          <div className="flex items-center gap-2 mb-2">
            <Sparkles className="w-4 h-4 text-[var(--accent-gold)]" />
            <h2 className="font-display text-lg font-semibold">Smart Meal Suggestions</h2>
          </div>
          <p className="text-xs text-[var(--text-muted)] mb-3">
            High-match recipes prioritizing expiring pantry ingredients.
          </p>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {suggestions.map((r) => (
              <div key={r.id} className="p-2.5 rounded-xl bg-[var(--bg-subtle)]/60 flex items-center justify-between gap-2 text-xs">
                <div className="min-w-0">
                  <div className="font-semibold truncate">{r.title}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">
                    {r.availability_percentage}% match • {r.cuisine}
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setEditingPlan(null)
                    setFormDate(weekStart)
                    setFormSlot('dinner')
                    setFormRecipeId(String(r.id))
                    setFormCustomName('')
                    setFormServings(String(r.servings))
                    setFormNotes('')
                    setModalOpen(true)
                  }}
                  className="sp-btn-secondary px-2.5 py-1 text-[11px] shrink-0"
                >
                  Schedule
                </button>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Assign / Edit Meal Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="sp-card max-w-md w-full p-5 shadow-xl">
            <div className="flex items-center justify-between pb-2 border-b border-[var(--border-subtle)]">
              <h3 className="font-display text-lg font-semibold">{editingPlan ? 'Edit Planned Meal' : 'Assign Meal'}</h3>
              <button type="button" onClick={() => setModalOpen(false)}><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={handleSaveMeal} className="mt-4 space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label className="block font-semibold mb-1">Date</label>
                  <input type="date" required value={formDate} onChange={(e) => setFormDate(e.target.value)} className="sp-input w-full" />
                </div>
                <div>
                  <label className="block font-semibold mb-1">Meal Slot</label>
                  <select
                    value={formSlot}
                    onChange={(e) => setFormSlot(e.target.value as MealPlanItem['meal_slot'])}
                    className="sp-input w-full"
                  >
                    {MEAL_SLOTS.map((s) => <option key={s.key} value={s.key}>{s.label}</option>)}
                  </select>
                </div>
              </div>

              <div>
                <label className="block font-semibold mb-1">Choose Recipe</label>
                <select value={formRecipeId} onChange={(e) => setFormRecipeId(e.target.value)} className="sp-input w-full">
                  <option value="">— Custom Meal (type below) —</option>
                  {allRecipes.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.title} ({r.availability_percentage}% match)
                    </option>
                  ))}
                </select>
              </div>

              {!formRecipeId && (
                <div>
                  <label className="block font-semibold mb-1">Custom Meal Name *</label>
                  <input
                    type="text"
                    required
                    value={formCustomName}
                    onChange={(e) => setFormCustomName(e.target.value)}
                    placeholder="e.g. Leftovers Bowl"
                    className="sp-input w-full"
                  />
                </div>
              )}

              <div>
                <label className="block font-semibold mb-1">Servings</label>
                <input
                  type="number"
                  min="1"
                  max="30"
                  value={formServings}
                  onChange={(e) => setFormServings(e.target.value)}
                  className="sp-input w-full"
                />
              </div>

              <div>
                <label className="block font-semibold mb-1">Notes</label>
                <input
                  type="text"
                  value={formNotes}
                  onChange={(e) => setFormNotes(e.target.value)}
                  placeholder="Optional prep reminder"
                  className="sp-input w-full"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setModalOpen(false)} className="sp-btn-secondary px-4 py-2">Cancel</button>
                <button type="submit" className="sp-btn-primary px-4 py-2">Save Meal</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
