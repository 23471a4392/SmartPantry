import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { SkeletonCard, SkeletonTable } from '../components/SkeletonCard'

describe('Skeleton Components', () => {
  it('renders accessible busy states for cards and tables', () => {
    render(
      <div>
        <SkeletonCard rows={3} />
        <SkeletonTable rows={4} />
      </div>
    )
    expect(screen.getByLabelText('Loading content')).toHaveAttribute('aria-busy', 'true')
    expect(screen.getByLabelText('Loading table')).toHaveAttribute('aria-busy', 'true')
  })
})
