const TOKEN_KEY = 'smartpantry_session_token'
const HOUSEHOLD_KEY = 'smartpantry_active_household'

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export function getStoredHouseholdId(): number | null {
  const raw = localStorage.getItem(HOUSEHOLD_KEY)
  if (!raw) return null
  const num = Number(raw)
  return Number.isFinite(num) && num > 0 ? num : null
}

export function setStoredHouseholdId(id: number | null): void {
  if (id) {
    localStorage.setItem(HOUSEHOLD_KEY, String(id))
  } else {
    localStorage.removeItem(HOUSEHOLD_KEY)
  }
}

export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

function appendHouseholdQuery(path: string): string {
  const hhId = getStoredHouseholdId()
  if (!hhId || path.includes('household_id=')) return path
  const sep = path.includes('?') ? '&' : '?'
  return `${path}${sep}household_id=${hhId}`
}

export async function apiFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken()
  const headers = new Headers(options.headers || {})
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const url = path.startsWith('/api/auth/') ? path : appendHouseholdQuery(path)
  const response = await fetch(url, {
    ...options,
    headers,
  })

  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const data = await response.json()
      if (typeof data?.detail === 'string') {
        message = data.detail
      } else if (Array.isArray(data?.detail)) {
        message = data.detail.map((d: { msg?: string }) => d.msg || 'Validation error').join('; ')
      }
    } catch {
      // ignore non-json error bodies
    }
    throw new ApiError(message, response.status)
  }

  const contentType = response.headers.get('content-type') || ''
  if (contentType.includes('text/csv') || contentType.includes('text/markdown') || contentType.includes('text/calendar') || contentType.startsWith('text/plain')) {
    return (await response.text()) as unknown as T
  }
  return (await response.json()) as T
}

export function formatCurrency(amount: number, currency = 'USD'): string {
  try {
    return new Intl.NumberFormat('en-US', {
      style: 'currency',
      currency,
      maximumFractionDigits: 2,
    }).format(amount)
  } catch {
    return `$${amount.toFixed(2)}`
  }
}
