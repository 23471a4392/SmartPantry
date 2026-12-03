import React, { useState } from 'react'
import { ArrowRight, Leaf, Lock, Mail, Sparkles, User, Users } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { ApiError } from '../services/api'

export function AuthScreen() {
  const { login, register } = useAuth()
  const { showToast } = useToast()
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('maya@smartpantry.local')
  const [password, setPassword] = useState('SmartPantry123!')
  const [fullName, setFullName] = useState('')
  const [householdName, setHouseholdName] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      if (mode === 'login') {
        await login(email, password)
        showToast('Signed in to SmartPantry.')
      } else {
        await register({
          email,
          full_name: fullName,
          password,
          household_name: householdName || undefined,
        })
        showToast('Account and household workspace created.')
      }
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : 'Unable to authenticate.'
      setError(msg)
    } finally {
      setSubmitting(false)
    }
  }

  const quickFillDemo = async (demoEmail: string, demoPass: string) => {
    setMode('login')
    setEmail(demoEmail)
    setPassword(demoPass)
    setError('')
    setSubmitting(true)
    try {
      await login(demoEmail, demoPass)
      showToast(`Signed in as ${demoEmail}`)
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Demo login failed.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4 sm:p-8 bg-[var(--bg-canvas)]">
      <div className="w-full max-w-4xl grid md:grid-cols-12 sp-card overflow-hidden shadow-xl">
        {/* Left Botanical Brand Column */}
        <div
          className="md:col-span-5 p-7 sm:p-9 flex flex-col justify-between text-[#F7F1E5]"
          style={{ backgroundColor: '#183D32' }}
        >
          <div>
            <div className="inline-flex items-center gap-2.5 px-3 py-1.5 rounded-full bg-[#F7F1E5]/10 text-xs font-medium tracking-wide">
              <Leaf className="w-3.5 h-3.5 text-[#D4AC63]" />
              Local-First Kitchen Intelligence
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-semibold mt-5 tracking-tight">
              SmartPantry
            </h1>
            <p className="text-[#A8B89A] text-sm font-medium mt-1.5">
              Waste Less. Cook Smarter. Live Better.
            </p>
            <p className="text-[#F7F1E5]/80 text-sm mt-5 leading-relaxed">
              Track household ingredients, rescue food before expiry, match recipes to your pantry, plan weekly meals, and cut grocery waste.
            </p>
          </div>

          <div className="mt-8 pt-6 border-t border-[#F7F1E5]/15 space-y-2.5">
            <div className="text-xs uppercase tracking-wider text-[#A8B89A] font-semibold">
              Local Seeded Accounts (RBAC)
            </div>
            <button
              type="button"
              onClick={() => quickFillDemo('maya@smartpantry.local', 'SmartPantry123!')}
              disabled={submitting}
              className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[#F7F1E5]/10 hover:bg-[#F7F1E5]/15 transition-colors flex items-center justify-between text-xs"
            >
              <div>
                <div className="font-semibold text-[#F7F1E5]">Maya Nair (Owner)</div>
                <div className="text-[#A8B89A]">maya@smartpantry.local</div>
              </div>
              <Sparkles className="w-4 h-4 text-[#D4AC63]" />
            </button>
            <button
              type="button"
              onClick={() => quickFillDemo('arjun@smartpantry.local', 'MemberPass123!')}
              disabled={submitting}
              className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[#F7F1E5]/10 hover:bg-[#F7F1E5]/15 transition-colors flex items-center justify-between text-xs"
            >
              <div>
                <div className="font-semibold text-[#F7F1E5]">Arjun Rao (Member)</div>
                <div className="text-[#A8B89A]">arjun@smartpantry.local</div>
              </div>
              <Users className="w-4 h-4 text-[#A8B89A]" />
            </button>
          </div>
        </div>

        {/* Right Form Column */}
        <div className="md:col-span-7 p-7 sm:p-9 bg-[var(--bg-surface)]">
          <div className="flex gap-2 p-1 rounded-xl bg-[var(--bg-subtle)] w-fit mb-6">
            <button
              type="button"
              onClick={() => {
                setMode('login')
                setError('')
              }}
              className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                mode === 'login' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : 'text-[var(--text-muted)]'
              }`}
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register')
                setEmail('')
                setPassword('')
                setError('')
              }}
              className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-colors ${
                mode === 'register' ? 'bg-[var(--brand-forest)] text-[#F7F1E5]' : 'text-[var(--text-muted)]'
              }`}
            >
              Create Account
            </button>
          </div>

          <h2 className="font-display text-2xl font-semibold">
            {mode === 'login' ? 'Welcome back to your kitchen' : 'Start your household pantry'}
          </h2>
          <p className="text-sm text-[var(--text-muted)] mt-1">
            {mode === 'login'
              ? 'Sign in with your local SmartPantry credentials.'
              : 'Create a local account and an independent household workspace.'}
          </p>

          {error && (
            <div
              className="mt-4 px-3.5 py-2.5 rounded-xl text-sm border"
              style={{
                backgroundColor: 'rgba(184, 59, 59, 0.09)',
                borderColor: 'var(--status-expired)',
                color: 'var(--status-expired)',
              }}
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            {mode === 'register' && (
              <>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-[var(--text-muted)] mb-1.5">
                    Full Name
                  </label>
                  <div className="relative">
                    <User className="w-4 h-4 absolute left-3 top-3 text-[var(--text-muted)]" />
                    <input
                      type="text"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="e.g. Priya Sharma"
                      className="sp-input w-full pl-9"
                    />
                  </div>
                </div>
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wide text-[var(--text-muted)] mb-1.5">
                    Household Name (Optional)
                  </label>
                  <div className="relative">
                    <Users className="w-4 h-4 absolute left-3 top-3 text-[var(--text-muted)]" />
                    <input
                      type="text"
                      value={householdName}
                      onChange={(e) => setHouseholdName(e.target.value)}
                      placeholder="e.g. Sharma Family Kitchen"
                      className="sp-input w-full pl-9"
                    />
                  </div>
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-[var(--text-muted)] mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 absolute left-3 top-3 text-[var(--text-muted)]" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@example.com"
                  className="sp-input w-full pl-9"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-[var(--text-muted)] mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 absolute left-3 top-3 text-[var(--text-muted)]" />
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Minimum 6 characters"
                  className="sp-input w-full pl-9"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="sp-btn-primary w-full py-2.5 px-4 text-sm flex items-center justify-center gap-2 mt-2"
            >
              {submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Household Workspace'}
              <ArrowRight className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
