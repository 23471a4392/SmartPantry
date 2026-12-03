import {
  Apple,
  Beef,
  CakeSlice,
  Carrot,
  Coffee,
  Cookie,
  Croissant,
  Fish,
  Flame,
  Milk,
  Package,
  Snowflake,
  Sparkles,
  Wheat,
} from 'lucide-react'

const CATEGORY_META: Record<string, { bg: string; fg: string; Icon: typeof Carrot }> = {
  Vegetables: { bg: '#E3ECE4', fg: '#183D32', Icon: Carrot },
  Fruits: { bg: '#F4E3DC', fg: '#C66B4E', Icon: Apple },
  Dairy: { bg: '#F4ECD8', fg: '#8F6B24', Icon: Milk },
  Grains: { bg: '#EFE6D5', fg: '#6E522C', Icon: Wheat },
  Pulses: { bg: '#EFE1D6', fg: '#924D2E', Icon: Sparkles },
  Meat: { bg: '#F2DDDD', fg: '#8B3232', Icon: Beef },
  Seafood: { bg: '#E1ECEA', fg: '#2C5E5F', Icon: Fish },
  Spices: { bg: '#F3E1D4', fg: '#A34822', Icon: Flame },
  Snacks: { bg: '#F2EAD4', fg: '#8B6520', Icon: Cookie },
  Beverages: { bg: '#E4ECE5', fg: '#29573C', Icon: Coffee },
  'Frozen foods': { bg: '#E4EAE7', fg: '#39554B', Icon: Snowflake },
  Bakery: { bg: '#F1E4D1', fg: '#8C5927', Icon: Croissant },
  Other: { bg: '#EAE8E0', fg: '#4D5148', Icon: Package },
}

export function CategoryBadge({ category, size = 'md' }: { category: string; size?: 'sm' | 'md' }) {
  const meta = CATEGORY_META[category] || CATEGORY_META.Other
  const Icon = meta.Icon
  const dim = size === 'sm' ? 'w-7 h-7 rounded-lg' : 'w-9 h-9 rounded-xl'
  const iconDim = size === 'sm' ? 'w-3.5 h-3.5' : 'w-4 h-4'

  return (
    <div
      className={`${dim} flex items-center justify-center shrink-0 border border-black/5`}
      style={{ backgroundColor: meta.bg, color: meta.fg }}
      title={category}
    >
      <Icon className={iconDim} />
    </div>
  )
}

export function RecipeBotanicalThumb({ cuisine, mealType }: { cuisine: string; mealType: string }) {
  const isSweet = mealType === 'Desserts' || mealType === 'Beverages'
  const bg = isSweet ? '#F3E4D8' : cuisine.includes('Indian') ? '#EFE5CE' : '#E3ECE4'
  const fg = isSweet ? '#C66B4E' : '#183D32'
  const Icon = mealType === 'Desserts' ? CakeSlice : mealType === 'Beverages' ? Coffee : Flame

  return (
    <div
      className="w-11 h-11 rounded-xl flex items-center justify-center shrink-0 border border-black/5"
      style={{ backgroundColor: bg, color: fg }}
    >
      <Icon className="w-5 h-5" />
    </div>
  )
}
