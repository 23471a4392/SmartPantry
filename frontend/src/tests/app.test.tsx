import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import App from '../App'
import { AuthScreen } from '../components/AuthScreen'
import { ExpiryBadge } from '../components/ExpiryBadge'
import { ThemeProvider } from '../context/ThemeContext'
import { ToastProvider } from '../context/ToastContext'
import { AuthProvider } from '../context/AuthContext'

describe('SmartPantry Frontend Tests', () => {
  beforeEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('renders ExpiryBadge status labels correctly', () => {
    render(
      <ExpiryBadge
        info={{
          bucket: 'expired',
          status_label: 'Expired 2d ago',
          indicator_color: 'red',
          days_remaining: -2,
          priority_score: 102,
          is_urgent: true,
          is_expired: true,
        }}
      />
    )
    expect(screen.getByText('Expired 2d ago')).toBeInTheDocument()
  })

  it('renders AuthScreen with login, register switch, and local RBAC demo accounts', () => {
    render(
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <AuthScreen />
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    )
    expect(screen.getByText('SmartPantry')).toBeInTheDocument()
    expect(screen.getByText('Maya Nair (Owner)')).toBeInTheDocument()
    expect(screen.getByText('Arjun Rao (Member)')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Create Account' }))
    expect(screen.getByText('Start your household pantry')).toBeInTheDocument()
  })

  it('signs in and renders Dashboard KPIs and navigation when API responds', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input)
      if (url.includes('/api/auth/me')) {
        return new Response(
          JSON.stringify({
            id: 1,
            email: 'maya@smartpantry.local',
            full_name: 'Maya Nair',
            preferred_theme: 'light',
            currency: 'USD',
            avatar_color: '#183D32',
            active_household: { id: 1, name: 'Botanical Kitchen', role: 'owner', default_currency: 'USD' },
            active_role: 'owner',
            households: [{ id: 1, name: 'Botanical Kitchen', role: 'owner', default_currency: 'USD' }],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        )
      }
      if (url.includes('/api/notifications')) {
        return new Response(JSON.stringify({ notifications: [], unread_count: 0 }), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        })
      }
      if (url.includes('/api/dashboard')) {
        return new Response(
          JSON.stringify({
            household: { id: 1, name: 'Botanical Kitchen', currency: 'USD' },
            kpis: {
              total_ingredients: 28,
              expiring_soon_count: 5,
              expired_count: 2,
              low_stock_count: 3,
              recipes_available_count: 6,
              total_recipes_count: 28,
              wastage_count: 3,
              wastage_estimated_cost: 5.05,
              pending_grocery_spend: 7.5,
              recent_purchased_spend: 4.5,
              today_planned_meals: 2,
            },
            recently_added: [],
            upcoming_expiry_alerts: [],
            low_stock_alerts: [],
            recommended_recipes: [],
            consumption_overview: [],
          }),
          { status: 200, headers: { 'Content-Type': 'application/json' } }
        )
      }
      return new Response(JSON.stringify({}), { status: 200, headers: { 'Content-Type': 'application/json' } })
    })

    vi.stubGlobal('fetch', fetchMock)
    localStorage.setItem('smartpantry_session_token', 'test-token')

    render(<App />)

    await waitFor(() => {
      expect(screen.getByText('Pantry Command Desk')).toBeInTheDocument()
      expect(fetchMock).toHaveBeenCalledWith(expect.stringContaining('/api/notifications'), expect.anything())
    })
    expect(screen.getByText('28')).toBeInTheDocument()
    expect(screen.getByText('Pantry Inventory')).toBeInTheDocument()
    expect(screen.getByText('Expiry Tracker')).toBeInTheDocument()
    expect(screen.getByLabelText('Mobile quick navigation')).toBeInTheDocument()

    // Verify theme toggle updates root data-theme attribute
    const themeBtn = screen.getByRole('button', { name: 'Toggle color theme' })
    expect(document.documentElement.getAttribute('data-theme')).toBe('light')
    fireEvent.click(themeBtn)
    await waitFor(() => {
      expect(document.documentElement.getAttribute('data-theme')).toBe('dark')
    })
  })
})
