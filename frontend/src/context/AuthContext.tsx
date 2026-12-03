import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { apiFetch, getStoredHouseholdId, getStoredToken, setStoredHouseholdId, setStoredToken } from '../services/api'
import { UserProfile } from '../types'
import { useTheme } from './ThemeContext'

interface AuthContextValue {
  user: UserProfile | null
  loading: boolean
  refreshUser: () => Promise<void>
  login: (email: string, password: string) => Promise<void>
  register: (payload: { email: string; full_name: string; password: string; household_name?: string }) => Promise<void>
  logout: () => Promise<void>
  switchHousehold: (householdId: number) => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const { setTheme } = useTheme()

  const refreshUser = useCallback(async () => {
    const token = getStoredToken()
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const hhId = getStoredHouseholdId()
      const me = await apiFetch<UserProfile>(`/api/auth/me${hhId ? `?household_id=${hhId}` : ''}`)
      setUser(me)
      if (me.active_household) {
        setStoredHouseholdId(me.active_household.id)
      }
      if (me.preferred_theme) {
        setTheme(me.preferred_theme)
      }
    } catch {
      setStoredToken(null)
      setStoredHouseholdId(null)
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [setTheme])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ token: string; user: UserProfile }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    setStoredToken(res.token)
    if (res.user.active_household) {
      setStoredHouseholdId(res.user.active_household.id)
    }
    if (res.user.preferred_theme) {
      setTheme(res.user.preferred_theme)
    }
    setUser(res.user)
  }

  const register = async (payload: { email: string; full_name: string; password: string; household_name?: string }) => {
    const res = await apiFetch<{ token: string; user: UserProfile }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    })
    setStoredToken(res.token)
    if (res.user.active_household) {
      setStoredHouseholdId(res.user.active_household.id)
    }
    setUser(res.user)
  }

  const logout = async () => {
    try {
      await apiFetch('/api/auth/logout', { method: 'POST' })
    } catch {
      // ignore if token already expired
    }
    setStoredToken(null)
    setStoredHouseholdId(null)
    setUser(null)
  }

  const switchHousehold = async (householdId: number) => {
    setStoredHouseholdId(householdId)
    await refreshUser()
  }

  return (
    <AuthContext.Provider value={{ user, loading, refreshUser, login, register, logout, switchHousehold }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
