import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { EmptyState } from '../components/EmptyState'

describe('EmptyState', () => {
  it('renders title, description, and invokes optional action callback', () => {
    const onAction = vi.fn()
    render(
      <EmptyState
        title="No items found"
        description="Try resetting your active filters."
        actionLabel="Reset Filters"
        onAction={onAction}
      />
    )
    expect(screen.getByText('No items found')).toBeInTheDocument()
    expect(screen.getByText('Try resetting your active filters.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Reset Filters' }))
    expect(onAction).toHaveBeenCalledTimes(1)
  })
})
