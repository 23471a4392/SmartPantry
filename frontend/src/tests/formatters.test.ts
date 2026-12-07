import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  apiFetch,
  formatCurrency,
  getStoredHouseholdId,
  getStoredToken,
  setStoredHouseholdId,
  setStoredToken,
} from '../services/api'

describe('API client utilities and formatCurrency', () => {
  afterEach(() => {
    localStorage.clear()
    vi.restoreAllMocks()
  })

  it('formats currencies and safely falls back on unknown codes', () => {
    expect(formatCurrency(12.5, 'USD')).toBe('$12.50')
    expect(formatCurrency(10, 'INVALID_CODE')).toBe('$10.00')
  })

  it('persists session token and household id in localStorage', () => {
    setStoredToken('abc-123')
    setStoredHouseholdId(42)
    expect(getStoredToken()).toBe('abc-123')
    expect(getStoredHouseholdId()).toBe(42)
    setStoredToken(null)
    setStoredHouseholdId(null)
    expect(getStoredToken()).toBeNull()
    expect(getStoredHouseholdId()).toBeNull()
  })

  it('returns raw text for text/markdown responses and JSON for application/json', async () => {
    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response('# Groceries\n- [ ] Milk', {
          status: 200,
          headers: { 'content-type': 'text/markdown; charset=utf-8' },
        })
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ status: 'ok' }), {
          status: 200,
          headers: { 'content-type': 'application/json' },
        })
      )

    const md = await apiFetch<string>('/api/grocery/export/markdown')
    expect(md).toContain('# Groceries')

    const json = await apiFetch<{ status: string }>('/api/health')
    expect(json.status).toBe('ok')
  })
})
