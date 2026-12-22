import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { LayoutShell } from '../components/LayoutShell'
import { apiFetch } from '../services/api'

vi.mock('../context/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      email: 'maya@smartpantry.local',
      full_name: 'Maya Nair',
      preferred_theme: 'light',
      currency: 'USD',
      avatar_color: '#183D32',
      active_role: 'owner',
      active_household: { id: 1, name: 'Botanical Kitchen', role: 'owner', default_currency: 'USD' },
      households: [{ id: 1, name: 'Botanical Kitchen', role: 'owner', default_currency: 'USD' }],
    },
    logout: vi.fn(),
    switchHousehold: vi.fn(),
  }),
}))

vi.mock('../context/ThemeContext', () => ({
  useTheme: () => ({ theme: 'light', toggleTheme: vi.fn(), setTheme: vi.fn() }),
}))

vi.mock('../services/api', () => ({
  apiFetch: vi.fn(async () => ({ notifications: [], unread_count: 0 })),
}))

describe('LayoutShell keyboard shortcut', () => {
  it('displays Ctrl+K hint and focuses search input on Ctrl+K', async () => {
    render(
      <LayoutShell activePage="dashboard" onNavigate={vi.fn()}>
        <div>Content</div>
      </LayoutShell>
    )
    await waitFor(() => {
      expect(apiFetch).toHaveBeenCalledWith('/api/notifications')
    })
    expect(screen.getByText('Ctrl+K')).toBeInTheDocument()
    const input = screen.getByPlaceholderText(/Global search/i)
    fireEvent.keyDown(window, { key: 'k', ctrlKey: true })
    expect(document.activeElement).toBe(input)
  })
})
