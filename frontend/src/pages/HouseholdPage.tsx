import React, { useCallback, useEffect, useState } from 'react'
import { Home, Plus, ShieldCheck, Trash2, UserPlus } from 'lucide-react'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { apiFetch } from '../services/api'

interface HouseholdDetail {
  household: {
    id: number
    name: string
    description: string
    dietary_preferences: string[]
    default_currency: string
    low_stock_threshold: number
    expiry_warning_days: number
  }
  current_user_role: 'owner' | 'member'
  members: {
    id: number
    user_id: number | null
    display_name: string
    email: string
    role: 'owner' | 'member'
    joined_at: string
  }[]
}

export function HouseholdPage() {
  const { refreshUser, switchHousehold } = useAuth()
  const { showToast } = useToast()

  const [data, setData] = useState<HouseholdDetail | null>(null)
  const [summary, setSummary] = useState<{
    available_ingredients: number
    pending_groceries: number
    planned_meals: number
    member_contributions: { member_id: number; display_name: string; role: string; total_actions: number; recipes_cooked: number }[]
  } | null>(null)
  const [loading, setLoading] = useState(true)

  // Edit household form
  const [hhName, setHhName] = useState('')
  const [hhDesc, setHhDesc] = useState('')
  const [hhPrefs, setHhPrefs] = useState('')
  const [hhCurrency, setHhCurrency] = useState('USD')
  const [hhWarningDays, setHhWarningDays] = useState('3')

  // Create new household
  const [newHhName, setNewHhName] = useState('')
  const [newHhDesc, setNewHhDesc] = useState('')

  // Add member
  const [memberName, setMemberName] = useState('')
  const [memberEmail, setMemberEmail] = useState('')
  const [memberRole, setMemberRole] = useState<'member' | 'owner'>('member')

  const [removeTarget, setRemoveTarget] = useState<{ id: number; display_name: string } | null>(null)

  const loadHousehold = useCallback(async () => {
    setLoading(true)
    try {
      const [res, sumRes] = await Promise.all([
        apiFetch<HouseholdDetail>('/api/households/current'),
        apiFetch<{
          available_ingredients: number
          pending_groceries: number
          planned_meals: number
          member_contributions: { member_id: number; display_name: string; role: string; total_actions: number; recipes_cooked: number }[]
        }>('/api/households/summary'),
      ])
      setData(res)
      setSummary(sumRes)
      setHhName(res.household.name)
      setHhDesc(res.household.description)
      setHhPrefs((res.household.dietary_preferences || []).join(', '))
      setHhCurrency(res.household.default_currency)
      setHhWarningDays(String(res.household.expiry_warning_days))
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load household', 'error')
    } finally {
      setLoading(false)
    }
  }, [showToast])

  useEffect(() => {
    loadHousehold()
  }, [loadHousehold])

  const isOwner = data?.current_user_role === 'owner'

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiFetch('/api/households/current', {
        method: 'PATCH',
        body: JSON.stringify({
          name: hhName,
          description: hhDesc,
          dietary_preferences: hhPrefs.split(',').map((s) => s.trim()).filter(Boolean),
          default_currency: hhCurrency,
          expiry_warning_days: Number(hhWarningDays) || 3,
        }),
      })
      showToast('Household settings updated.')
      await refreshUser()
      loadHousehold()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Update failed', 'error')
    }
  }

  const toggleDietaryPreset = (preset: string) => {
    const current = hhPrefs
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    const exists = current.some((p) => p.toLowerCase() === preset.toLowerCase())
    const next = exists
      ? current.filter((p) => p.toLowerCase() !== preset.toLowerCase())
      : [...current, preset]
    setHhPrefs(next.join(', '))
  }

  const handleCreateHousehold = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newHhName.trim()) return
    try {
      const created = await apiFetch<{ id: number; name: string }>('/api/households', {
        method: 'POST',
        body: JSON.stringify({ name: newHhName.trim(), description: newHhDesc.trim() }),
      })
      setNewHhName('')
      setNewHhDesc('')
      await switchHousehold(created.id)
      showToast(`Created and switched to "${created.name}".`)
      loadHousehold()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to create household', 'error')
    }
  }

  const handleAddMember = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await apiFetch('/api/households/members', {
        method: 'POST',
        body: JSON.stringify({
          display_name: memberName,
          email: memberEmail,
          role: memberRole,
        }),
      })
      showToast(`Added ${memberName} to household.`)
      setMemberName('')
      setMemberEmail('')
      loadHousehold()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not add member', 'error')
    }
  }

  const handleRoleChange = async (memberId: number, role: 'owner' | 'member') => {
    try {
      await apiFetch(`/api/households/members/${memberId}`, {
        method: 'PATCH',
        body: JSON.stringify({ role }),
      })
      showToast(`Updated member role to ${role}.`)
      loadHousehold()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Role update failed', 'error')
    }
  }

  const handleRemoveMember = async () => {
    if (!removeTarget) return
    try {
      await apiFetch(`/api/households/members/${removeTarget.id}`, { method: 'DELETE' })
      showToast(`Removed ${removeTarget.display_name}.`)
      setRemoveTarget(null)
      loadHousehold()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Removal failed', 'error')
    }
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className="font-display text-2xl sm:text-3xl font-semibold">Household Management</h1>
        <p className="text-sm text-[var(--text-muted)]">
          Shared kitchen inventory, household preferences, and local owner/member access control.
        </p>
      </div>

      {!loading && !isOwner && (
        <div
          className="sp-card px-4 py-3 text-xs flex items-center gap-2"
          style={{ backgroundColor: 'rgba(212, 172, 99, 0.16)', borderColor: 'var(--accent-gold)' }}
        >
          <ShieldCheck className="w-4 h-4 text-[var(--brand-forest)]" />
          <span>
            You are signed in with the <strong>member</strong> role. You can manage pantry inventory, recipes, groceries, and meals; only a household <strong>owner</strong> can edit household settings or manage members.
          </span>
        </div>
      )}

      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="sp-card p-3.5">
            <div className="text-xs text-[var(--text-muted)]">Available Stock</div>
            <div className="font-display text-2xl font-semibold tabular-nums mt-0.5">{summary.available_ingredients}</div>
          </div>
          <div className="sp-card p-3.5">
            <div className="text-xs text-[var(--text-muted)]">Pending Groceries</div>
            <div className="font-display text-2xl font-semibold tabular-nums mt-0.5">{summary.pending_groceries}</div>
          </div>
          <div className="sp-card p-3.5">
            <div className="text-xs text-[var(--text-muted)]">Upcoming Planned Meals</div>
            <div className="font-display text-2xl font-semibold tabular-nums mt-0.5">{summary.planned_meals}</div>
          </div>
          <div className="sp-card p-3.5">
            <div className="text-xs text-[var(--text-muted)]">Top Contributor</div>
            <div className="font-display text-base font-semibold truncate mt-1">
              {summary.member_contributions[0]?.display_name || '—'}
            </div>
            <div className="text-[11px] text-[var(--text-muted)]">
              {summary.member_contributions[0]?.total_actions ?? 0} kitchen action(s)
            </div>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-12 gap-4">
        {/* Household Profile & Preferences */}
        <form onSubmit={handleSaveProfile} className="lg:col-span-6 sp-card p-5 space-y-3.5">
          <div className="flex items-center gap-2 pb-2 border-b border-[var(--border-subtle)]">
            <Home className="w-4 h-4 text-[var(--brand-forest)]" />
            <h2 className="font-display text-lg font-semibold">Active Household Profile</h2>
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Household Name</label>
            <input
              type="text"
              required
              disabled={!isOwner}
              value={hhName}
              onChange={(e) => setHhName(e.target.value)}
              className="sp-input w-full disabled:opacity-60"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Description</label>
            <textarea
              rows={2}
              disabled={!isOwner}
              value={hhDesc}
              onChange={(e) => setHhDesc(e.target.value)}
              className="sp-input w-full disabled:opacity-60"
            />
          </div>

          <div>
            <label className="block text-xs font-semibold mb-1">Dietary Preferences (comma-separated)</label>
            <input
              type="text"
              disabled={!isOwner}
              value={hhPrefs}
              onChange={(e) => setHhPrefs(e.target.value)}
              placeholder="e.g. Vegetarian, High-Protein"
              className="sp-input w-full disabled:opacity-60"
            />
            <div className="flex flex-wrap gap-1.5 mt-2">
              {['Vegetarian', 'Vegan', 'Gluten-Free', 'Dairy-Free', 'High-Protein', 'Zero-Waste'].map((preset) => {
                const active = hhPrefs
                  .split(',')
                  .map((s) => s.trim().toLowerCase())
                  .includes(preset.toLowerCase())
                return (
                  <button
                    key={preset}
                    type="button"
                    disabled={!isOwner}
                    onClick={() => toggleDietaryPreset(preset)}
                    aria-pressed={active}
                    className={`px-2.5 py-1 rounded-full text-[11px] font-medium border transition-colors disabled:opacity-50 ${
                      active
                        ? 'bg-[var(--brand-forest)] text-[#F7F1E5] border-[var(--brand-forest)]'
                        : 'bg-[var(--bg-subtle)] text-[var(--text-secondary)] border-[var(--border-subtle)] hover:border-[var(--brand-forest)]'
                    }`}
                  >
                    {active ? `✓ ${preset}` : `+ ${preset}`}
                  </button>
                )
              })}
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold mb-1">Currency</label>
              <select
                disabled={!isOwner}
                value={hhCurrency}
                onChange={(e) => setHhCurrency(e.target.value)}
                className="sp-input w-full disabled:opacity-60"
              >
                <option value="USD">USD ($)</option>
                <option value="INR">INR (₹)</option>
                <option value="EUR">EUR (€)</option>
                <option value="GBP">GBP (£)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold mb-1">Urgent Expiry Window (days)</label>
              <input
                type="number"
                min="1"
                max="30"
                disabled={!isOwner}
                value={hhWarningDays}
                onChange={(e) => setHhWarningDays(e.target.value)}
                className="sp-input w-full disabled:opacity-60"
              />
            </div>
          </div>

          {isOwner && (
            <button type="submit" className="sp-btn-primary px-4 py-2 text-xs">
              Save Household Profile
            </button>
          )}
        </form>

        {/* Member Management */}
        <div className="lg:col-span-6 sp-card p-5 space-y-4">
          <div className="flex items-center justify-between pb-2 border-b border-[var(--border-subtle)]">
            <h2 className="font-display text-lg font-semibold">Household Members ({data?.members.length ?? 0})</h2>
          </div>

          <div className="divide-y divide-[var(--border-subtle)]">
            {data?.members.map((m) => (
              <div key={m.id} className="py-2.5 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div>
                  <div className="font-semibold text-sm">{m.display_name}</div>
                  <div className="text-[var(--text-muted)]">{m.email}</div>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    disabled={!isOwner}
                    value={m.role}
                    onChange={(e) => handleRoleChange(m.id, e.target.value as 'owner' | 'member')}
                    className="sp-input text-xs py-1 disabled:opacity-60"
                    aria-label={`Role for ${m.display_name}`}
                  >
                    <option value="owner">Owner</option>
                    <option value="member">Member</option>
                  </select>
                  {isOwner && (
                    <button
                      type="button"
                      onClick={() => setRemoveTarget({ id: m.id, display_name: m.display_name })}
                      className="p-1.5 rounded-lg hover:bg-[var(--bg-subtle)] text-[var(--status-expired)]"
                      aria-label={`Remove ${m.display_name}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>

          {isOwner && (
            <form onSubmit={handleAddMember} className="pt-3 border-t border-[var(--border-subtle)] space-y-2.5 text-xs">
              <div className="font-semibold inline-flex items-center gap-1.5">
                <UserPlus className="w-4 h-4" /> Add Household Member
              </div>
              <div className="grid sm:grid-cols-3 gap-2">
                <input
                  type="text"
                  required
                  value={memberName}
                  onChange={(e) => setMemberName(e.target.value)}
                  placeholder="Name"
                  className="sp-input"
                />
                <input
                  type="email"
                  required
                  value={memberEmail}
                  onChange={(e) => setMemberEmail(e.target.value)}
                  placeholder="Email"
                  className="sp-input"
                />
                <select
                  value={memberRole}
                  onChange={(e) => setMemberRole(e.target.value as 'member' | 'owner')}
                  className="sp-input"
                >
                  <option value="member">Member</option>
                  <option value="owner">Owner</option>
                </select>
              </div>
              <button type="submit" className="sp-btn-secondary px-3.5 py-2 text-xs">
                Add Member
              </button>
            </form>
          )}
        </div>
      </div>

      {/* Create Another Household */}
      <form onSubmit={handleCreateHousehold} className="sp-card p-5 flex flex-col sm:flex-row gap-3 items-end">
        <div className="flex-1 w-full">
          <label className="block text-xs font-semibold mb-1">Create New Household Workspace</label>
          <input
            type="text"
            required
            value={newHhName}
            onChange={(e) => setNewHhName(e.target.value)}
            placeholder="e.g. Weekend Cottage Pantry"
            className="sp-input w-full"
          />
        </div>
        <div className="flex-1 w-full">
          <label className="block text-xs font-semibold mb-1">Notes</label>
          <input
            type="text"
            value={newHhDesc}
            onChange={(e) => setNewHhDesc(e.target.value)}
            placeholder="Optional description"
            className="sp-input w-full"
          />
        </div>
        <button type="submit" className="sp-btn-primary px-4 py-2 text-xs inline-flex items-center gap-1.5 shrink-0">
          <Plus className="w-4 h-4" /> Create &amp; Switch
        </button>
      </form>

      <ConfirmDialog
        open={Boolean(removeTarget)}
        title={`Remove ${removeTarget?.display_name}?`}
        description="Removes this member from the current household workspace."
        confirmLabel="Remove Member"
        destructive
        onConfirm={handleRemoveMember}
        onCancel={() => setRemoveTarget(null)}
      />
    </div>
  )
}
