import React, { useCallback, useEffect, useState } from 'react'
import {
  Check,
  ChefHat,
  Clock,
  Flame,
  Heart,
  Minus,
  Plus,
  Printer,
  Search,
  ShoppingCart,
  Sparkles,
  Trash2,
  Utensils,
  X,
} from 'lucide-react'
import { RecipeBotanicalThumb } from '../components/CategoryArt'
import { RecipeStepTimer } from '../components/RecipeStepTimer'
import { useToast } from '../context/ToastContext'
import { apiFetch } from '../services/api'
import { RecipeMatch } from '../types'

interface RecipesResponse {
  recipes: RecipeMatch[]
  summary: {
    total: number
    ready_count: number
    expiring_rescue_count: number
    favourites_count: number
  }
  facets: {
    cuisines: string[]
    meal_types: string[]
    dietary_options: string[]
  }
}

export function RecipesPage({ initialRecipeId = null }: { initialRecipeId?: number | null }) {
  const { showToast } = useToast()
  const [data, setData] = useState<RecipesResponse | null>(null)
  const [loading, setLoading] = useState(true)

  const [search, setSearch] = useState('')
  const [cuisine, setCuisine] = useState('All')
  const [mealType, setMealType] = useState('All')
  const [difficulty, setDifficulty] = useState('All')
  const [dietary, setDietary] = useState('All')
  const [maxPrepTime, setMaxPrepTime] = useState('')
  const [sortBy, setSortBy] = useState('recommended')
  const [matchTier, setMatchTier] = useState<'all' | 'ready' | 'expiring' | 'missing'>('all')
  const [favouritesOnly, setFavouritesOnly] = useState(false)

  // Detail modal
  const [selectedRecipe, setSelectedRecipe] = useState<RecipeMatch | null>(null)
  const [servingOverride, setServingOverride] = useState<number>(2)
  const [cookingBusy, setCookingBusy] = useState(false)

  // Create recipe modal
  const [createOpen, setCreateOpen] = useState(false)
  const [newRecipe, setNewRecipe] = useState({
    title: '',
    description: '',
    cuisine: 'Indian',
    meal_type: 'Dinner',
    difficulty: 'Easy',
    prep_time_minutes: 10,
    cook_time_minutes: 20,
    servings: 2,
    dietary_tags: 'Vegetarian',
    ingredients_text: 'Tomatoes | 3 | pcs\nOnion | 1 | pcs\nRice | 200 | g',
    instructions_text: 'Prepare and chop vegetables.\nCook rice and sauté aromatics until fragrant.',
  })

  const loadRecipes = useCallback(async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({
        search,
        cuisine,
        meal_type: mealType,
        difficulty,
        dietary,
        sort_by: sortBy,
        match_tier: matchTier,
        favourites_only: String(favouritesOnly),
      })
      if (maxPrepTime) params.set('max_prep_time', maxPrepTime)
      const res = await apiFetch<RecipesResponse>(`/api/recipes?${params.toString()}`)
      setData(res)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load recipes', 'error')
    } finally {
      setLoading(false)
    }
  }, [search, cuisine, mealType, difficulty, dietary, maxPrepTime, sortBy, matchTier, favouritesOnly, showToast])

  useEffect(() => {
    loadRecipes()
  }, [loadRecipes])

  const openRecipeDetail = useCallback(async (recipeId: number, servings?: number) => {
    try {
      const detail = await apiFetch<RecipeMatch>(
        `/api/recipes/${recipeId}${servings ? `?servings=${servings}` : ''}`
      )
      setSelectedRecipe(detail)
      setServingOverride(detail.servings)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to load recipe details', 'error')
    }
  }, [showToast])

  useEffect(() => {
    if (initialRecipeId) {
      openRecipeDetail(initialRecipeId)
    }
  }, [initialRecipeId, openRecipeDetail])

  const toggleFavourite = async (recipeId: number, e?: React.MouseEvent) => {
    e?.stopPropagation()
    try {
      const res = await apiFetch<{ is_favourite: boolean }>(`/api/recipes/${recipeId}/favourite`, {
        method: 'POST',
      })
      showToast(res.is_favourite ? 'Saved to favourite recipes.' : 'Removed from favourites.')
      loadRecipes()
      if (selectedRecipe && selectedRecipe.id === recipeId) {
        setSelectedRecipe({ ...selectedRecipe, is_favourite: res.is_favourite })
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to update favourite', 'error')
    }
  }

  const handleAddMissingToGrocery = async (recipe: RecipeMatch) => {
    try {
      const res = await apiFetch<{ message: string }>(`/api/recipes/${recipe.id}/add-missing-to-grocery`, {
        method: 'POST',
        body: JSON.stringify({ servings: servingOverride }),
      })
      showToast(res.message)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to add missing items', 'error')
    }
  }

  const handleCookRecipe = async (recipe: RecipeMatch) => {
    setCookingBusy(true)
    try {
      const res = await apiFetch<{ deducted_items: { ingredient: string; deducted_quantity: number; unit: string }[] }>(
        `/api/recipes/${recipe.id}/cook`,
        {
          method: 'POST',
          body: JSON.stringify({ servings: servingOverride, deduct_inventory: true }),
        }
      )
      showToast(`Cooked ${recipe.title}! Updated ${res.deducted_items.length} pantry ingredient(s).`)
      loadRecipes()
      openRecipeDetail(recipe.id, servingOverride)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not mark recipe as cooked', 'error')
    } finally {
      setCookingBusy(false)
    }
  }

  const handleCreateRecipe = async (e: React.FormEvent) => {
    e.preventDefault()
    const ingredients = newRecipe.ingredients_text
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean)
      .map((line) => {
        const [name, qtyStr, unit] = line.split('|').map((s) => s.trim())
        return {
          ingredient_name: name || 'Ingredient',
          quantity: Math.max(0.1, Number(qtyStr) || 1),
          unit: unit || 'pcs',
          is_optional: false,
          substitutes: [],
        }
      })

    const instructions = newRecipe.instructions_text
      .split('\n')
      .map((line) => line.trim())
      .filter(Boolean)
      .map((text, idx) => ({
        step_number: idx + 1,
        instruction_text: text,
        duration_minutes: 5,
      }))

    try {
      await apiFetch('/api/recipes', {
        method: 'POST',
        body: JSON.stringify({
          title: newRecipe.title,
          description: newRecipe.description,
          cuisine: newRecipe.cuisine,
          meal_type: newRecipe.meal_type,
          difficulty: newRecipe.difficulty,
          prep_time_minutes: Number(newRecipe.prep_time_minutes),
          cook_time_minutes: Number(newRecipe.cook_time_minutes),
          servings: Number(newRecipe.servings),
          dietary_tags: newRecipe.dietary_tags.split(',').map((t) => t.trim()).filter(Boolean),
          ingredients,
          instructions,
        }),
      })
      showToast(`Added custom recipe "${newRecipe.title}".`)
      setCreateOpen(false)
      loadRecipes()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to create recipe', 'error')
    }
  }

  const handleDeleteCustomRecipe = async (recipe: RecipeMatch) => {
    try {
      await apiFetch(`/api/recipes/${recipe.id}`, { method: 'DELETE' })
      showToast(`Deleted custom recipe "${recipe.title}".`)
      setSelectedRecipe(null)
      loadRecipes()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Unable to delete recipe', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Smart Recipe Engine</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Local pantry matching, expiring ingredient rescue, substitutions, and one-click grocery sync.
          </p>
        </div>

        <button type="button" onClick={() => setCreateOpen(true)} className="sp-btn-primary px-4 py-2 text-sm inline-flex items-center gap-1.5 w-fit">
          <Plus className="w-4 h-4" /> Add Custom Recipe
        </button>
      </div>

      {/* Match Tier Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { key: 'all', label: 'All Recipes', count: data?.summary.total ?? 0 },
          { key: 'ready', label: '100% Ready to Cook', count: data?.summary.ready_count ?? 0 },
          { key: 'expiring', label: 'Uses Expiring Items', count: data?.summary.expiring_rescue_count ?? 0 },
          { key: 'missing', label: 'Needs Extra Groceries', count: (data?.summary.total ?? 0) - (data?.summary.ready_count ?? 0) },
        ].map((tab) => (
          <button
            key={tab.key}
            type="button"
            onClick={() => {
              setFavouritesOnly(false)
              setMatchTier(tab.key as typeof matchTier)
            }}
            className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors inline-flex items-center gap-2 ${
              !favouritesOnly && matchTier === tab.key
                ? 'bg-[var(--brand-forest)] text-[#F7F1E5] border-[var(--brand-forest)]'
                : 'bg-[var(--bg-surface)] border-[var(--border-subtle)] hover:bg-[var(--bg-subtle)]'
            }`}
          >
            {tab.label}
            <span className="px-1.5 py-0.5 rounded-full text-[11px] bg-black/10 tabular-nums">{tab.count}</span>
          </button>
        ))}
        <button
          type="button"
          onClick={() => setFavouritesOnly((prev) => !prev)}
          className={`px-3.5 py-2 rounded-xl text-xs font-semibold border transition-colors inline-flex items-center gap-1.5 ${
            favouritesOnly
              ? 'bg-[var(--accent-terracotta)] text-[#FFFCF6] border-[var(--accent-terracotta)]'
              : 'bg-[var(--bg-surface)] border-[var(--border-subtle)]'
          }`}
        >
          <Heart className="w-3.5 h-3.5" /> Favourites ({data?.summary.favourites_count ?? 0})
        </button>
      </div>

      {/* Multi-Filter Bar */}
      <div className="sp-card p-3.5 grid sm:grid-cols-2 lg:grid-cols-6 gap-2.5">
        <div className="relative lg:col-span-2">
          <Search className="w-4 h-4 absolute left-3 top-2.5 text-[var(--text-muted)]" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search recipe title or ingredient (e.g. tomato, rice)..."
            className="sp-input w-full pl-9 pr-8"
          />
          {search && (
            <button
              type="button"
              onClick={() => setSearch('')}
              className="absolute right-2.5 top-2.5 text-[var(--text-muted)] hover:text-[var(--text-primary)]"
              aria-label="Clear recipe search"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        <select value={cuisine} onChange={(e) => setCuisine(e.target.value)} className="sp-input" aria-label="Filter by cuisine">
          <option value="All">All Cuisines</option>
          {data?.facets.cuisines.map((c) => (
            <option key={c} value={c}>{c}</option>
          ))}
        </select>

        <select value={mealType} onChange={(e) => setMealType(e.target.value)} className="sp-input" aria-label="Filter by meal type">
          <option value="All">All Meal Types</option>
          {data?.facets.meal_types.map((m) => (
            <option key={m} value={m}>{m}</option>
          ))}
        </select>

        <select value={dietary} onChange={(e) => setDietary(e.target.value)} className="sp-input" aria-label="Filter by dietary preference">
          <option value="All">All Dietary</option>
          {data?.facets.dietary_options.map((d) => (
            <option key={d} value={d}>{d}</option>
          ))}
        </select>

        <div className="flex gap-2">
          <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="sp-input flex-1" aria-label="Filter by difficulty">
            <option value="All">Any Difficulty</option>
            <option value="Easy">Easy</option>
            <option value="Medium">Medium</option>
            <option value="Hard">Hard</option>
          </select>
          <select value={maxPrepTime} onChange={(e) => setMaxPrepTime(e.target.value)} className="sp-input flex-1" aria-label="Max prep time">
            <option value="">Any Prep</option>
            <option value="10">≤ 10m prep</option>
            <option value="15">≤ 15m prep</option>
            <option value="20">≤ 20m prep</option>
          </select>
          <select value={sortBy} onChange={(e) => setSortBy(e.target.value)} className="sp-input flex-1" aria-label="Sort recipes">
            <option value="recommended">Recommended</option>
            <option value="fastest">Fastest</option>
            <option value="fewest_missing">Fewest Missing</option>
            <option value="highest_match">Highest Match %</option>
          </select>
        </div>
      </div>

      {/* Recipes Grid */}
      {loading ? (
        <div className="sp-card p-10 text-center text-sm text-[var(--text-muted)]">Matching recipes with your pantry...</div>
      ) : !data || data.recipes.length === 0 ? (
        <div className="sp-card p-10 text-center text-sm text-[var(--text-muted)] space-y-3">
          <p>No recipes matched your current filters.</p>
          <button
            type="button"
            onClick={() => {
              setSearch('')
              setCuisine('All')
              setMealType('All')
              setDifficulty('All')
              setDietary('All')
              setMaxPrepTime('')
              setMatchTier('all')
              setFavouritesOnly(false)
            }}
            className="sp-btn-secondary px-4 py-2 text-xs"
          >
            Reset All Recipe Filters
          </button>
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {data.recipes.map((recipe) => (
            <div
              key={recipe.id}
              onClick={() => openRecipeDetail(recipe.id)}
              className="sp-card sp-card-interactive p-4 cursor-pointer flex flex-col justify-between"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-start gap-3 min-w-0">
                    <RecipeBotanicalThumb cuisine={recipe.cuisine} mealType={recipe.meal_type} />
                    <div className="min-w-0">
                      <h3 className="font-display text-base font-semibold leading-snug">{recipe.title}</h3>
                      <div className="text-xs text-[var(--text-muted)] mt-0.5">
                        {recipe.cuisine} • {recipe.meal_type} • {recipe.difficulty}
                      </div>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => toggleFavourite(recipe.id, e)}
                    className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)] shrink-0"
                    aria-label="Toggle favourite"
                  >
                    <Heart
                      className="w-4 h-4"
                      style={{
                        color: recipe.is_favourite ? 'var(--accent-terracotta)' : 'var(--text-muted)',
                        fill: recipe.is_favourite ? 'var(--accent-terracotta)' : 'none',
                      }}
                    />
                  </button>
                </div>

                <p className="text-xs text-[var(--text-muted)] mt-2.5 line-clamp-2">{recipe.description}</p>

                {/* Availability Progress */}
                <div className="mt-3">
                  <div className="flex justify-between text-xs font-semibold mb-1">
                    <span>Pantry Match</span>
                    <span
                      style={{
                        color: recipe.is_fully_available ? 'var(--status-safe)' : 'var(--accent-terracotta)',
                      }}
                    >
                      {recipe.availability_percentage}%
                    </span>
                  </div>
                  <div className="h-1.5 rounded-full bg-[var(--bg-subtle)] overflow-hidden">
                    <div
                      className="h-full rounded-full transition-all"
                      style={{
                        width: `${recipe.availability_percentage}%`,
                        backgroundColor: recipe.is_fully_available ? 'var(--status-safe)' : 'var(--accent-gold)',
                      }}
                    />
                  </div>
                </div>

                {/* Badges */}
                <div className="flex flex-wrap gap-1.5 mt-3">
                  {recipe.is_fully_available ? (
                    <span
                      className="text-[11px] font-semibold px-2 py-0.5 rounded-full inline-flex items-center gap-1"
                      style={{ backgroundColor: 'rgba(46, 111, 78, 0.14)', color: 'var(--status-safe)' }}
                    >
                      <Check className="w-3 h-3" /> Ready to Cook
                    </span>
                  ) : (
                    <span
                      className="text-[11px] font-semibold px-2 py-0.5 rounded-full"
                      style={{ backgroundColor: 'rgba(212, 172, 99, 0.2)', color: 'var(--status-upcoming)' }}
                    >
                      Missing {recipe.missing_count} item{recipe.missing_count > 1 ? 's' : ''}
                    </span>
                  )}
                  {recipe.uses_expiring_ingredients && (
                    <span
                      className="text-[11px] font-semibold px-2 py-0.5 rounded-full inline-flex items-center gap-1"
                      style={{ backgroundColor: 'rgba(198, 107, 78, 0.14)', color: 'var(--accent-terracotta)' }}
                    >
                      <Flame className="w-3 h-3" /> Rescues Expiring
                    </span>
                  )}
                  {(recipe.pantry_substitutes_count ?? 0) > 0 && (
                    <span
                      className="text-[11px] font-semibold px-2 py-0.5 rounded-full inline-flex items-center gap-1"
                      style={{ backgroundColor: 'rgba(168, 184, 154, 0.25)', color: 'var(--brand-forest)' }}
                    >
                      <Sparkles className="w-3 h-3" /> {recipe.pantry_substitutes_count} Swap in Pantry
                    </span>
                  )}
                  {recipe.speed_label && (
                    <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-[var(--bg-subtle)] text-[var(--text-muted)]">
                      {recipe.speed_label}
                    </span>
                  )}
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-[var(--border-subtle)] flex items-center justify-between text-xs text-[var(--text-muted)]">
                <span className="inline-flex items-center gap-1">
                  <Clock className="w-3.5 h-3.5" /> Prep {recipe.prep_time_minutes}m + Cook {recipe.cook_time_minutes}m
                </span>
                <span>{recipe.servings} servings</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Recipe Detail Modal */}
      {selectedRecipe && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/55 backdrop-blur-[2px] p-4 overflow-y-auto">
          <div className="sp-card max-w-3xl w-full p-5 sm:p-6 shadow-2xl my-8 max-h-[90vh] overflow-y-auto">
            <div className="flex items-start justify-between gap-3 pb-3 border-b border-[var(--border-subtle)]">
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-terracotta)]">
                  {selectedRecipe.cuisine} • {selectedRecipe.meal_type} • {selectedRecipe.difficulty}
                </div>
                <h2 className="font-display text-2xl font-semibold mt-0.5">{selectedRecipe.title}</h2>
                <p className="text-sm text-[var(--text-muted)] mt-1">{selectedRecipe.description}</p>
              </div>
              <button type="button" onClick={() => setSelectedRecipe(null)} className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)]">
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Meta + Serving Adjuster */}
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 bg-[var(--bg-subtle)]/70 p-3.5 rounded-xl">
              <div className="flex flex-wrap gap-4 text-xs">
                <span>Prep: <strong>{selectedRecipe.prep_time_minutes} min</strong></span>
                <span>Cook: <strong>{selectedRecipe.cook_time_minutes} min</strong></span>
                <span>Match: <strong>{selectedRecipe.availability_percentage}%</strong></span>
              </div>

              <div className="flex items-center gap-2 text-xs font-semibold">
                <span>Servings:</span>
                <button
                  type="button"
                  onClick={() => {
                    const next = Math.max(1, servingOverride - 1)
                    openRecipeDetail(selectedRecipe.id, next)
                  }}
                  className="sp-btn-secondary p-1"
                  aria-label="Decrease servings"
                >
                  <Minus className="w-3.5 h-3.5" />
                </button>
                <span className="tabular-nums min-w-[24px] text-center">{servingOverride}</span>
                <button
                  type="button"
                  onClick={() => {
                    const next = Math.min(20, servingOverride + 1)
                    openRecipeDetail(selectedRecipe.id, next)
                  }}
                  className="sp-btn-secondary p-1"
                  aria-label="Increase servings"
                >
                  <Plus className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>

            {/* Ingredients & Missing */}
            <div className="mt-5 grid md:grid-cols-2 gap-4">
              <div>
                <h3 className="font-display text-base font-semibold mb-2">Scaled Ingredients ({servingOverride} servings)</h3>
                <ul className="space-y-1.5 text-sm">
                  {selectedRecipe.ingredients.map((ing) => {
                    const isMissing = selectedRecipe.missing_ingredients.some(
                      (m) => m.ingredient_name === ing.ingredient_name
                    )
                    return (
                      <li
                        key={ing.id}
                        className="flex items-center justify-between px-3 py-1.5 rounded-lg bg-[var(--bg-subtle)]/50"
                      >
                        <span className="flex items-center gap-2">
                          <span
                            className="w-2 h-2 rounded-full"
                            style={{
                              backgroundColor: isMissing ? 'var(--status-urgent)' : 'var(--status-safe)',
                            }}
                          />
                          {ing.ingredient_name}
                          {ing.is_optional && <span className="text-[11px] text-[var(--text-muted)]">(optional)</span>}
                        </span>
                        <span className="font-semibold tabular-nums text-xs">
                          {ing.quantity} {ing.unit}
                        </span>
                      </li>
                    )
                  })}
                </ul>
              </div>

              <div className="space-y-3">
                <div>
                  <h3 className="font-display text-base font-semibold mb-2">Missing &amp; Substitutions</h3>
                  {selectedRecipe.missing_ingredients.length === 0 ? (
                    <div
                      className="p-3 rounded-xl text-xs"
                      style={{ backgroundColor: 'rgba(46, 111, 78, 0.12)', color: 'var(--status-safe)' }}
                    >
                      All required ingredients are stocked in your pantry!
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {selectedRecipe.missing_ingredients.map((m, idx) => (
                        <div key={idx} className="p-2.5 rounded-xl bg-[var(--bg-subtle)]/70 text-xs">
                          <div className="flex justify-between font-semibold">
                            <span>{m.ingredient_name}</span>
                            <span className="tabular-nums text-[var(--accent-terracotta)]">
                              Need {m.missing_quantity} {m.unit}
                            </span>
                          </div>
                          {m.substitutes.length > 0 && (
                            <div className="mt-1 text-[11px] text-[var(--text-muted)] flex items-start gap-1">
                              <Sparkles className="w-3 h-3 shrink-0 mt-0.5 text-[var(--accent-gold)]" />
                              <span>
                                Substitutes:{' '}
                                {m.substitutes
                                  .map((s) => `${s.substitute}${s.in_pantry ? ' (in pantry!)' : ''}`)
                                  .join(', ')}
                              </span>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {selectedRecipe.expiring_ingredients_used.length > 0 && (
                  <div
                    className="p-3 rounded-xl text-xs"
                    style={{ backgroundColor: 'rgba(198, 107, 78, 0.12)' }}
                  >
                    <div className="font-semibold text-[var(--accent-terracotta)]">Expiring Ingredients Used</div>
                    <div className="mt-1">
                      {selectedRecipe.expiring_ingredients_used.map((e) => `${e.name} (${e.days_remaining}d)`).join(', ')}
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Step-by-Step Instructions */}
            <div className="mt-5">
              <h3 className="font-display text-base font-semibold mb-2">Step-by-Step Cooking Instructions</h3>
              <ol className="space-y-2">
                {selectedRecipe.instructions.map((step) => (
                  <li key={step.id} className="flex gap-3 p-3 rounded-xl bg-[var(--bg-subtle)]/50 text-sm">
                    <span className="w-6 h-6 rounded-full bg-[var(--brand-forest)] text-[#F7F1E5] text-xs font-bold flex items-center justify-center shrink-0">
                      {step.step_number}
                    </span>
                    <div className="flex-1">
                      <p>{step.instruction_text}</p>
                      {step.duration_minutes > 0 && (
                        <div className="flex items-center gap-3 mt-1">
                          <span className="text-[11px] text-[var(--text-muted)]">~{step.duration_minutes} min</span>
                          <RecipeStepTimer minutes={step.duration_minutes} />
                        </div>
                      )}
                    </div>
                  </li>
                ))}
              </ol>
            </div>

            {/* Footer Actions */}
            <div className="no-print mt-5 pt-4 border-t border-[var(--border-subtle)] flex flex-wrap justify-between gap-2.5">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={(e) => toggleFavourite(selectedRecipe.id, e)}
                  className="sp-btn-secondary px-4 py-2 text-xs inline-flex items-center gap-1.5"
                >
                  <Heart className="w-4 h-4" />
                  {selectedRecipe.is_favourite ? 'Favourited' : 'Save Favourite'}
                </button>
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="sp-btn-secondary px-3.5 py-2 text-xs inline-flex items-center gap-1.5"
                >
                  <Printer className="w-4 h-4" />
                  Print Recipe
                </button>
                {!selectedRecipe.is_starter && (
                  <button
                    type="button"
                    onClick={() => handleDeleteCustomRecipe(selectedRecipe)}
                    className="px-3 py-2 text-xs font-semibold rounded-[10px] border border-[var(--status-expired)] text-[var(--status-expired)] hover:bg-[var(--status-expired)] hover:text-white inline-flex items-center gap-1"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Delete
                  </button>
                )}
              </div>

              <div className="flex flex-wrap gap-2">
                {selectedRecipe.missing_ingredients.length > 0 && (
                  <button
                    type="button"
                    onClick={() => handleAddMissingToGrocery(selectedRecipe)}
                    className="sp-btn-secondary px-4 py-2 text-xs inline-flex items-center gap-1.5"
                  >
                    <ShoppingCart className="w-4 h-4" /> Add Missing to Grocery List
                  </button>
                )}
                <button
                  type="button"
                  disabled={cookingBusy}
                  onClick={() => handleCookRecipe(selectedRecipe)}
                  className="sp-btn-primary px-4 py-2 text-xs inline-flex items-center gap-1.5"
                >
                  <Utensils className="w-4 h-4" />
                  {cookingBusy ? 'Updating Pantry...' : 'Mark as Cooked (Deduct Stock)'}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Create Custom Recipe Modal */}
      {createOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-[2px] p-4 overflow-y-auto">
          <div className="sp-card max-w-xl w-full p-5 shadow-2xl my-8">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--border-subtle)]">
              <h2 className="font-display text-lg font-semibold inline-flex items-center gap-2">
                <ChefHat className="w-5 h-5" /> Create Custom Recipe
              </h2>
              <button type="button" onClick={() => setCreateOpen(false)}>
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleCreateRecipe} className="mt-4 space-y-3 text-xs">
              <div>
                <label className="block font-semibold mb-1">Recipe Title *</label>
                <input
                  type="text"
                  required
                  value={newRecipe.title}
                  onChange={(e) => setNewRecipe({ ...newRecipe, title: e.target.value })}
                  className="sp-input w-full"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Description</label>
                <input
                  type="text"
                  value={newRecipe.description}
                  onChange={(e) => setNewRecipe({ ...newRecipe, description: e.target.value })}
                  className="sp-input w-full"
                />
              </div>
              <div className="grid grid-cols-3 gap-2.5">
                <div>
                  <label className="block font-semibold mb-1">Cuisine</label>
                  <input
                    type="text"
                    required
                    value={newRecipe.cuisine}
                    onChange={(e) => setNewRecipe({ ...newRecipe, cuisine: e.target.value })}
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block font-semibold mb-1">Meal Type</label>
                  <select
                    value={newRecipe.meal_type}
                    onChange={(e) => setNewRecipe({ ...newRecipe, meal_type: e.target.value })}
                    className="sp-input w-full"
                  >
                    <option>Breakfast</option>
                    <option>Lunch</option>
                    <option>Dinner</option>
                    <option>Snacks</option>
                    <option>Desserts</option>
                    <option>Beverages</option>
                  </select>
                </div>
                <div>
                  <label className="block font-semibold mb-1">Difficulty</label>
                  <select
                    value={newRecipe.difficulty}
                    onChange={(e) => setNewRecipe({ ...newRecipe, difficulty: e.target.value })}
                    className="sp-input w-full"
                  >
                    <option>Easy</option>
                    <option>Medium</option>
                    <option>Hard</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-3 gap-2.5">
                <div>
                  <label className="block font-semibold mb-1">Prep (min)</label>
                  <input
                    type="number"
                    min="0"
                    value={newRecipe.prep_time_minutes}
                    onChange={(e) => setNewRecipe({ ...newRecipe, prep_time_minutes: Number(e.target.value) })}
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block font-semibold mb-1">Cook (min)</label>
                  <input
                    type="number"
                    min="0"
                    value={newRecipe.cook_time_minutes}
                    onChange={(e) => setNewRecipe({ ...newRecipe, cook_time_minutes: Number(e.target.value) })}
                    className="sp-input w-full"
                  />
                </div>
                <div>
                  <label className="block font-semibold mb-1">Servings</label>
                  <input
                    type="number"
                    min="1"
                    value={newRecipe.servings}
                    onChange={(e) => setNewRecipe({ ...newRecipe, servings: Number(e.target.value) })}
                    className="sp-input w-full"
                  />
                </div>
              </div>
              <div>
                <label className="block font-semibold mb-1">Ingredients (one per line: Name | Qty | Unit)</label>
                <textarea
                  rows={3}
                  value={newRecipe.ingredients_text}
                  onChange={(e) => setNewRecipe({ ...newRecipe, ingredients_text: e.target.value })}
                  className="sp-input w-full font-mono"
                />
              </div>
              <div>
                <label className="block font-semibold mb-1">Instructions (one step per line)</label>
                <textarea
                  rows={3}
                  value={newRecipe.instructions_text}
                  onChange={(e) => setNewRecipe({ ...newRecipe, instructions_text: e.target.value })}
                  className="sp-input w-full"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setCreateOpen(false)} className="sp-btn-secondary px-4 py-2">
                  Cancel
                </button>
                <button type="submit" className="sp-btn-primary px-4 py-2">
                  Save Recipe
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
