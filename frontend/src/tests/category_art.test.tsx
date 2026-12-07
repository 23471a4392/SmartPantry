import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { CategoryBadge, RecipeBotanicalThumb } from '../components/CategoryArt'

describe('CategoryArt components', () => {
  it('renders badges for standard and unknown categories plus recipe thumbnails', () => {
    const categories = ['Vegetables', 'Dairy', 'Grains', 'Spices', 'Seafood', 'UnknownCustomCategory']
    render(
      <div>
        {categories.map((cat) => (
          <CategoryBadge key={cat} category={cat} size="sm" />
        ))}
        <RecipeBotanicalThumb cuisine="Indian" mealType="Dinner" />
        <RecipeBotanicalThumb cuisine="Italian" mealType="Desserts" />
      </div>
    )
    for (const cat of categories) {
      expect(screen.getByTitle(cat)).toBeInTheDocument()
    }
  })
})
