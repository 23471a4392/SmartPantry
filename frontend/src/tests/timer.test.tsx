import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { RecipeStepTimer } from '../components/RecipeStepTimer'

describe('RecipeStepTimer', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('starts, counts down, pauses, and resets cleanly', () => {
    vi.useFakeTimers()
    render(<RecipeStepTimer minutes={2} />)

    expect(screen.getByText('02:00')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Start step timer' }))
    act(() => {
      vi.advanceTimersByTime(3000)
    })
    expect(screen.getByText('01:57')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Pause step timer' }))
    act(() => {
      vi.advanceTimersByTime(3000)
    })
    expect(screen.getByText('01:57')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Reset step timer' }))
    expect(screen.getByText('02:00')).toBeInTheDocument()
  })
})
