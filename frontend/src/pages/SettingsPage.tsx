import React, { useCallback, useEffect, useState } from 'react'
import { Download, KeyRound, LogOut, Moon, Plus, Sun, Trash2, User } from 'lucide-react'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { useToast } from '../context/ToastContext'
import { apiFetch } from '../services/api'

interface CategoryRow {
  id: number
  name: string
  color: string
  is_default: boolean
}

interface UnitRow {
  id: number
  name: string
  abbreviation: string
  unit_type: string
  to_base_factor: number
  is_default: boolean
}

export function SettingsPage() {
  const { user, refreshUser, logout } = useAuth()
  const { theme, setTheme } = useTheme()
  const { showToast } = useToast()
  const isOwner = user?.active_role === 'owner'
  const [activeSessionsCount, setActiveSessionsCount] = useState<number>(1)

  const [fullName, setFullName] = useState(user?.full_name || '')
  const [currency, setCurrency] = useState(user?.currency || 'USD')
  const [avatarColor, setAvatarColor] = useState(user?.avatar_color || '#183D32')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')

  const [categories, setCategories] = useState<CategoryRow[]>([])
  const [newCatName, setNewCatName] = useState('')

  const [units, setUnits] = useState<UnitRow[]>([])
  const [newUnitName, setNewUnitName] = useState('')
  const [newUnitAbbr, setNewUnitAbbr] = useState('')
  const [newUnitType, setNewUnitType] = useState<'weight' | 'volume' | 'count'>('count')
  const [newUnitFactor, setNewUnitFactor] = useState('1')

  const [clearConfirmOpen, setClearConfirmOpen] = useState(false)

  const loadSettings = useCallback(async () => {
    try {
      const [cRes, uRes, sRes] = await Promise.all([
        apiFetch<{ categories: CategoryRow[] }>('/api/settings/categories'),
        apiFetch<{ units: UnitRow[] }>('/api/settings/units'),
        apiFetch<{ active_sessions_count: number }>('/api/auth/sessions'),
      ])
      setCategories(cRes.categories)
      setUnits(uRes.units)
      setActiveSessionsCount(sRes.active_sessions_count)
    } catch {
      // ignore
    }
  }, [])

  useEffect(() => {
    loadSettings()
  }, [loadSettings])

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiFetch('/api/auth/profile', {
        method: 'PATCH',
        body: JSON.stringify({
          full_name: fullName,
          currency,
          preferred_theme: theme,
          avatar_color: avatarColor,
        }),
      })
      await refreshUser()
      showToast('Profile and theme preference saved.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save profile', 'error')
    }
  }

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiFetch('/api/auth/password', {
        method: 'POST',
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      })
      setCurrentPassword('')
      setNewPassword('')
      showToast('Password updated.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Password change failed', 'error')
    }
  }

  const handleAddCategory = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newCatName.trim()) return
    try {
      await apiFetch('/api/settings/categories', {
        method: 'POST',
        body: JSON.stringify({ name: newCatName.trim(), color: '#183D32' }),
      })
      setNewCatName('')
      showToast('Custom category added.')
      loadSettings()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not add category', 'error')
    }
  }

  const handleDeleteCategory = async (id: number) => {
    try {
      await apiFetch(`/api/settings/categories/${id}`, { method: 'DELETE' })
      showToast('Category deleted.')
      loadSettings()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  const handleAddUnit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newUnitName.trim() || !newUnitAbbr.trim()) return
    try {
      await apiFetch('/api/settings/units', {
        method: 'POST',
        body: JSON.stringify({
          name: newUnitName.trim(),
          abbreviation: newUnitAbbr.trim(),
          unit_type: newUnitType,
          to_base_factor: Number(newUnitFactor) || 1,
        }),
      })
      setNewUnitName('')
      setNewUnitAbbr('')
      showToast('Custom measurement unit added.')
      loadSettings()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not add unit', 'error')
    }
  }

  const handleDeleteUnit = async (id: number) => {
    try {
      await apiFetch(`/api/settings/units/${id}`, { method: 'DELETE' })
      showToast('Measurement unit deleted.')
      loadSettings()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  const handleClearData = async () => {
    try {
      await apiFetch('/api/settings/clear-household-data', { method: 'POST' })
      setClearConfirmOpen(false)
      showToast('Cleared household pantry, grocery, meal plan, and waste records.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to clear data', 'error')
    }
  }

  const handleLogoutAllSessions = async () => {
    try {
      await apiFetch('/api/auth/logout-all', { method: 'POST' })
      showToast('Signed out from all active sessions.')
      await logout()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to sign out all sessions', 'error')
    }
  }

  const handleExportBackup = async () => {
    try {
      const backup = await apiFetch<Record<string, unknown>>('/api/settings/export/json')
      const blob = new Blob([JSON.stringify(backup, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = 'smartpantry_household_backup.json'
      a.click()
      URL.revokeObjectURL(url)
      showToast('Exported household JSON backup.')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Backup export failed', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold">Profile &amp; Settings</h1>
          <p className="text-sm text-[var(--text-muted)]">
            Manage your profile, appearance mode, custom pantry categories, and measurement units.
          </p>
        </div>
        {isOwner && (
          <button
            type="button"
            onClick={handleExportBackup}
            className="sp-btn-secondary px-3.5 py-2 text-xs inline-flex items-center gap-1.5 w-fit"
          >
            <Download className="w-3.5 h-3.5" /> Export Household Backup (JSON)
          </button>
        )}
      </div>

      <div className="grid lg:grid-cols-12 gap-4">
        {/* User Profile & Appearance */}
        <form onSubmit={handleSaveProfile} className="lg:col-span-6 sp-card p-5 space-y-3.5">
          <div className="flex items-center gap-2 pb-2 border-b border-[var(--border-subtle)]">
            <User className="w-4 h-4 text-[var(--brand-forest)]" />
            <h2 className="font-display text-lg font-semibold">User Profile &amp; Appearance</h2>
          </div>

          <div className="grid sm:grid-cols-2 gap-3 text-xs">
            <div>
              <label className="block font-semibold mb-1">Full Name</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="sp-input w-full"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">Display Currency</label>
              <select value={currency} onChange={(e) => setCurrency(e.target.value)} className="sp-input w-full">
                <option value="USD">USD ($)</option>
                <option value="INR">INR (₹)</option>
                <option value="EUR">EUR (€)</option>
                <option value="GBP">GBP (£)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">Color Theme</label>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => setTheme('light')}
                className={`px-3.5 py-2 rounded-xl text-xs font-semibold border inline-flex items-center gap-1.5 ${
                  theme === 'light'
                    ? 'bg-[var(--brand-forest)] text-[#F7F1E5] border-[var(--brand-forest)]'
                    : 'bg-[var(--bg-subtle)] border-[var(--border-subtle)]'
                }`}
              >
                <Sun className="w-3.5 h-3.5" /> Warm Cream (Light)
              </button>
              <button
                type="button"
                onClick={() => setTheme('dark')}
                className={`px-3.5 py-2 rounded-xl text-xs font-semibold border inline-flex items-center gap-1.5 ${
                  theme === 'dark'
                    ? 'bg-[var(--brand-forest)] text-[#F7F1E5] border-[var(--brand-forest)]'
                    : 'bg-[var(--bg-subtle)] border-[var(--border-subtle)]'
                }`}
              >
                <Moon className="w-3.5 h-3.5" /> Charcoal Botanical (Dark)
              </button>
            </div>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1.5">Avatar Accent Color</label>
            <div className="flex flex-wrap items-center gap-2">
              {[
                { hex: '#183D32', label: 'Deep Forest' },
                { hex: '#C66B4E', label: 'Terracotta' },
                { hex: '#D4AC63', label: 'Muted Gold' },
                { hex: '#2E6F4E', label: 'Herb Green' },
                { hex: '#6F8763', label: 'Sage Leaf' },
                { hex: '#292B26', label: 'Charcoal' },
              ].map((swatch) => {
                const selected = avatarColor.toLowerCase() === swatch.hex.toLowerCase()
                return (
                  <button
                    key={swatch.hex}
                    type="button"
                    onClick={() => setAvatarColor(swatch.hex)}
                    title={swatch.label}
                    aria-label={`Select avatar color ${swatch.label}`}
                    aria-pressed={selected}
                    className={`w-7 h-7 rounded-full border-2 transition-transform ${
                      selected ? 'scale-110 ring-2 ring-[var(--brand-forest)] ring-offset-2' : 'border-transparent hover:scale-105'
                    }`}
                    style={{ backgroundColor: swatch.hex }}
                  />
                )
              })}
            </div>
          </div>

          <button type="submit" className="sp-btn-primary px-4 py-2 text-xs">
            Save Profile Preferences
          </button>
        </form>

        {/* Password Change */}
        <form onSubmit={handleChangePassword} className="lg:col-span-6 sp-card p-5 space-y-3.5">
          <div className="flex items-center gap-2 pb-2 border-b border-[var(--border-subtle)]">
            <KeyRound className="w-4 h-4 text-[var(--accent-terracotta)]" />
            <h2 className="font-display text-lg font-semibold">Security &amp; Password</h2>
          </div>

          <div className="text-xs space-y-3">
            <div>
              <label className="block font-semibold mb-1">Current Password</label>
              <input
                type="password"
                required
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                className="sp-input w-full"
              />
            </div>
            <div>
              <label className="block font-semibold mb-1">New Password (min 6 chars)</label>
              <input
                type="password"
                required
                minLength={6}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="sp-input w-full"
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
            <button type="submit" className="sp-btn-secondary px-4 py-2 text-xs">
              Update Password
            </button>
            <button
              type="button"
              onClick={handleLogoutAllSessions}
              className="px-3.5 py-2 rounded-[10px] border border-[var(--border-subtle)] bg-[var(--bg-subtle)] text-xs font-semibold inline-flex items-center gap-1.5 hover:border-[var(--status-expired)] hover:text-[var(--status-expired)]"
            >
              <LogOut className="w-3.5 h-3.5" />
              Sign Out All Sessions ({activeSessionsCount})
            </button>
          </div>
        </form>

        {/* Custom Categories */}
        <div className="lg:col-span-6 sp-card p-5 space-y-3">
          <h2 className="font-display text-lg font-semibold">Category Management</h2>
          <div className="flex flex-wrap gap-1.5">
            {categories.map((c) => (
              <span
                key={c.id}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-[var(--bg-subtle)]"
              >
                <span>{c.name}</span>
                {!c.is_default && isOwner && (
                  <button
                    type="button"
                    onClick={() => handleDeleteCategory(c.id)}
                    className="text-[var(--status-expired)]"
                    aria-label={`Delete ${c.name}`}
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                )}
              </span>
            ))}
          </div>

          {isOwner && (
            <form onSubmit={handleAddCategory} className="flex gap-2 pt-2">
              <input
                type="text"
                value={newCatName}
                onChange={(e) => setNewCatName(e.target.value)}
                placeholder="New custom category (e.g. Ferments)"
                className="sp-input flex-1"
              />
              <button type="submit" className="sp-btn-primary px-3 py-2 text-xs inline-flex items-center gap-1">
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
          )}
        </div>

        {/* Custom Units */}
        <div className="lg:col-span-6 sp-card p-5 space-y-3">
          <h2 className="font-display text-lg font-semibold">Custom Measurement Units</h2>
          <div className="flex flex-wrap gap-1.5">
            {units.map((u) => (
              <span
                key={u.id}
                className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-[var(--bg-subtle)]"
              >
                <span>
                  {u.name} ({u.abbreviation})
                </span>
                {!u.is_default && isOwner && (
                  <button
                    type="button"
                    onClick={() => handleDeleteUnit(u.id)}
                    className="text-[var(--status-expired)]"
                    aria-label={`Delete ${u.name}`}
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                )}
              </span>
            ))}
          </div>

          {isOwner && (
            <form onSubmit={handleAddUnit} className="grid grid-cols-2 sm:grid-cols-6 gap-2 pt-2 text-xs">
              <input
                type="text"
                value={newUnitName}
                onChange={(e) => setNewUnitName(e.target.value)}
                placeholder="Name (Jar)"
                className="sp-input sm:col-span-2"
              />
              <input
                type="text"
                value={newUnitAbbr}
                onChange={(e) => setNewUnitAbbr(e.target.value)}
                placeholder="Abbr (jar)"
                className="sp-input"
              />
              <select value={newUnitType} onChange={(e) => setNewUnitType(e.target.value as 'weight' | 'volume' | 'count')} className="sp-input">
                <option value="count">Count</option>
                <option value="weight">Weight</option>
                <option value="volume">Volume</option>
              </select>
              <input
                type="number"
                step="0.1"
                min="0.1"
                value={newUnitFactor}
                onChange={(e) => setNewUnitFactor(e.target.value)}
                placeholder="Factor"
                title="Conversion factor to base unit"
                className="sp-input"
              />
              <button type="submit" className="sp-btn-primary px-3 py-2 inline-flex items-center justify-center gap-1">
                <Plus className="w-3.5 h-3.5" /> Add
              </button>
            </form>
          )}
        </div>
      </div>

      {/* Danger Zone (Owner Only) */}
      {isOwner && (
        <div className="sp-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-[var(--status-expired)]/40">
          <div>
            <h3 className="font-display text-base font-semibold text-[var(--status-expired)]">
              Clear Active Household Data
            </h3>
            <p className="text-xs text-[var(--text-muted)]">
              Empties pantry inventory, grocery items, meal plans, and waste logs for the current household (useful to start from an empty pantry).
            </p>
          </div>
          <button
            type="button"
            onClick={() => setClearConfirmOpen(true)}
            className="px-4 py-2 text-xs font-semibold rounded-[10px] border border-[var(--status-expired)] text-[var(--status-expired)] hover:bg-[var(--status-expired)] hover:text-white transition-colors shrink-0"
          >
            Clear Household Data
          </button>
        </div>
      )}

      <ConfirmDialog
        open={clearConfirmOpen}
        title="Clear all pantry & planning data?"
        description="This deletes all ingredients, grocery items, meal plans, and waste records in the active household. This cannot be undone."
        confirmLabel="Yes, Clear All"
        destructive
        onConfirm={handleClearData}
        onCancel={() => setClearConfirmOpen(false)}
      />
    </div>
  )
}
