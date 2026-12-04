import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { RecipesPage } from '../pages/RecipesPage'
import { RecipeMatch } from '../types'

const sampleRecipe: RecipeMatch = {
  id: 101,
  title: 'Herb Lemon Herb Pasta',
  slug: 'herb-lemon-pasta',
  description: 'Bright weeknight botanical pasta.',
  cuisine: 'Italian',
  meal_type: 'Dinner',
  difficulty: 'Easy',
  prep_time_minutes: 10,
  cook_time_minutes: 15,
  total_time_minutes: 25,
  servings: 2,
  base_servings: 2,
  dietary_tags: ['Vegetarian'],
  image_url: '',
  is_starter: true,
  is_favourite: false,
  availability_percentage: 100,
  is_fully_available: true,
  uses_expiring_ingredients: false,
  match_tier: '100_available',
  missing_count: 0,
  recommendation_score: 95,
  pantry_substitutes_count: 0,
  matched_ingredients: [
    {
      ingredient_name: 'Pasta',
      required_quantity: 200,
      unit: 'g',
      available_quantity: 500,
      is_optional: false,
      status: 'available',
    },
  ],
  missing_ingredients: [],
  expiring_ingredients_used: [],
  substitution_suggestions: [],
  ingredients: [
    {
      id: 1,
      ingredient_name: 'Pasta',
      quantity: 200,
      unit: 'g',
      is_optional: false,
      substitutes: [],
    },
  ],
  instructions: [
    {
      id: 1,
      step_number: 1,
      instruction_text: 'Boil pasta until al dente.',
      duration_minutes: 10,
    },
  ],
}

const stableShowToast = vi.fn()

vi.mock('../context/ToastContext', () => ({
  useToast: () => ({ showToast: stableShowToast }),
}))

vi.mock('../services/api', () => ({
  apiFetch: vi.fn(async (path: string) => {
    if (path.startsWith('/api/recipes/101')) {
      return sampleRecipe
    }
    return {
      recipes: [sampleRecipe],
      summary: { total: 1, ready_count: 1, expiring_rescue_count: 0, favourites_count: 0 },
      facets: { cuisines: ['Italian'], meal_types: ['Dinner'], dietary_options: ['Vegetarian'] },
    }
  }),
}))

describe('RecipesPage print recipe action', () => {
  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('opens recipe modal and invokes window.print on Print Recipe click', async () => {
    const printSpy = vi.spyOn(window, 'print').mockImplementation(() => {})
    render(<RecipesPage initialRecipeId={101} />)

    const printBtn = await screen.findByRole('button', { name: /Print Recipe/i })
    fireEvent.click(printBtn)

    await waitFor(() => {
      expect(printSpy).toHaveBeenCalledTimes(1)
    })
  })
})
