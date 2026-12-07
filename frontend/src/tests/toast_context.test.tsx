import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ToastProvider, useToast } from '../context/ToastContext'

function ToastTrigger() {
  const { showToast } = useToast()
  return (
    <div>
      <button type="button" onClick={() => showToast('Saved pantry item', 'success')}>Trigger Success</button>
      <button type="button" onClick={() => showToast('Something failed', 'error')}>Trigger Error</button>
    </div>
  )
}

describe('ToastProvider', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

  it('displays toasts, dismisses manually, and auto-expires after timeout', () => {
    vi.useFakeTimers()
    render(
      <ToastProvider>
        <ToastTrigger />
      </ToastProvider>
    )

    fireEvent.click(screen.getByRole('button', { name: 'Trigger Success' }))
    expect(screen.getByText('Saved pantry item')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Dismiss notification' }))
    expect(screen.queryByText('Saved pantry item')).not.toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Trigger Error' }))
    expect(screen.getByText('Something failed')).toBeInTheDocument()

    act(() => {
      vi.advanceTimersByTime(4300)
    })
    expect(screen.queryByText('Something failed')).not.toBeInTheDocument()
  })
})
