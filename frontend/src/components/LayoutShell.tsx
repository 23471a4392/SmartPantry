import React, { useEffect, useRef, useState } from 'react'
import {
  Activity,
  BarChart3,
  Bell,
  CalendarDays,
  ChefHat,
  Clock,
  Home,
  LayoutDashboard,
  Leaf,
  LogOut,
  Menu,
  Moon,
  Package,
  Search,
  Settings,
  ShoppingCart,
  Sun,
  Users,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { apiFetch } from '../services/api'
import { NotificationItem, PageKey } from '../types'

interface NavItem {
  key: PageKey
  label: string
  icon: typeof LayoutDashboard
}

const NAV_ITEMS: NavItem[] = [
  { key: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { key: 'inventory', label: 'Pantry Inventory', icon: Package },
  { key: 'expiry', label: 'Expiry Tracker', icon: Clock },
  { key: 'recipes', label: 'Smart Recipes', icon: ChefHat },
  { key: 'grocery', label: 'Grocery List', icon: ShoppingCart },
  { key: 'planner', label: 'Meal Planner', icon: CalendarDays },
  { key: 'analytics', label: 'Waste Analytics', icon: BarChart3 },
  { key: 'activity', label: 'Activity History', icon: Activity },
  { key: 'household', label: 'Household', icon: Users },
  { key: 'settings', label: 'Profile & Settings', icon: Settings },
]

interface GlobalSearchResult {
  ingredients: { id: number; name: string; category: string; quantity: number; unit: string }[]
  recipes: { id: number; title: string; cuisine: string; meal_type: string }[]
  groceries: { id: number; name: string; purchased: boolean; quantity: number; unit: string }[]
  activity: { id: number; summary: string; event_type: string }[]
}

interface LayoutShellProps {
  activePage: PageKey
  onNavigate: (page: PageKey, extra?: { recipeId?: number; searchTerm?: string }) => void
  children: React.ReactNode
}

export function LayoutShell({ activePage, onNavigate, children }: LayoutShellProps) {
  const { user, logout, switchHousehold } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const [mobileNavOpen, setMobileNavOpen] = useState(false)

  // Global Search state
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<GlobalSearchResult | null>(null)
  const [searchOpen, setSearchOpen] = useState(false)
  const searchInputRef = useRef<HTMLInputElement>(null)

  // Notifications state
  const [notifications, setNotifications] = useState<NotificationItem[]>([])
  const [notifOpen, setNotifOpen] = useState(false)

  const loadNotifications = async () => {
    try {
      const res = await apiFetch<{ notifications: NotificationItem[] }>('/api/notifications')
      setNotifications(res.notifications)
    } catch {
      // ignore transient errors
    }
  }

  useEffect(() => {
    loadNotifications()
  }, [activePage, user?.active_household?.id])

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        searchInputRef.current?.focus()
      }
      if (e.key === 'Escape') {
        setSearchOpen(false)
        setNotifOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  useEffect(() => {
    const trimmed = searchQuery.trim()
    if (trimmed.length < 1) {
      setSearchResults(null)
      return
    }
    const timer = window.setTimeout(async () => {
      try {
        const res = await apiFetch<GlobalSearchResult>(`/api/search?q=${encodeURIComponent(trimmed)}`)
        setSearchResults(res)
        setSearchOpen(true)
      } catch {
        setSearchResults(null)
      }
    }, 200)
    return () => window.clearTimeout(timer)
  }, [searchQuery])

  const handleNavClick = (page: PageKey) => {
    onNavigate(page)
    setMobileNavOpen(false)
  }

  const severeOnlyCount = notifications.filter((n) => n.severity === 'critical').length
  const warningOnlyCount = notifications.filter((n) => n.severity === 'warning').length
  const criticalCount = severeOnlyCount + warningOnlyCount

  return (
    <div className="min-h-screen flex bg-[var(--bg-canvas)] text-[var(--text-primary)]">
      {/* Desktop Sidebar */}
      <aside
        className="no-print hidden lg:flex flex-col w-64 shrink-0 border-r border-[var(--border-subtle)]"
        style={{ backgroundColor: theme === 'dark' ? '#191E19' : '#183D32', color: '#F7F1E5' }}
      >
        <div className="px-5 py-5 border-b border-white/10">
          <div className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#D4AC63]/20 flex items-center justify-center text-[#D4AC63]">
              <Leaf className="w-5 h-5" />
            </div>
            <div>
              <div className="font-display text-lg font-semibold leading-none tracking-tight">SmartPantry</div>
              <div className="text-[11px] text-[#A8B89A] mt-1">Waste Less. Cook Smarter.</div>
            </div>
          </div>

          {user && user.households.length > 0 && (
            <div className="mt-4">
              <label className="text-[10px] uppercase tracking-wider text-[#A8B89A] font-semibold block mb-1">
                Active Household
              </label>
              <div className="relative">
                <Home className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-[#A8B89A]" />
                <select
                  value={user.active_household?.id || ''}
                  onChange={(e) => switchHousehold(Number(e.target.value))}
                  className="w-full bg-white/10 text-[#F7F1E5] text-xs rounded-lg pl-8 pr-2.5 py-2 border border-white/15 focus:outline-none"
                  aria-label="Switch active household"
                >
                  {user.households.map((hh) => (
                    <option key={hh.id} value={hh.id} className="text-[#292B26] bg-[#F7F1E5]">
                      {hh.name} ({hh.role})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          )}
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto" aria-label="Main navigation">
          {NAV_ITEMS.map(({ key, label, icon: Icon }) => {
            const active = activePage === key
            return (
              <button
                key={key}
                type="button"
                onClick={() => handleNavClick(key)}
                className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors text-left ${
                  active
                    ? 'bg-[#F7F1E5] text-[#183D32] font-semibold shadow-sm'
                    : 'text-[#F7F1E5]/85 hover:bg-white/10 hover:text-[#F7F1E5]'
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{label}</span>
              </button>
            )
          })}
        </nav>

        <div className="p-3.5 border-t border-white/10">
          <div className="flex items-center gap-2.5 px-2 py-1.5">
            <div
              className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-[#F7F1E5] shrink-0 border border-white/20"
              style={{ backgroundColor: user?.avatar_color || '#C66B4E' }}
            >
              {user?.full_name.slice(0, 2).toUpperCase() || 'SP'}
            </div>
            <div className="min-w-0 flex-1">
              <div className="text-xs font-semibold truncate">{user?.full_name}</div>
              <div className="text-[11px] text-[#A8B89A] capitalize">{user?.active_role} role</div>
            </div>
            <button
              type="button"
              onClick={logout}
              className="p-1.5 rounded-lg hover:bg-white/10 text-[#F7F1E5]/80 hover:text-[#F7F1E5]"
              title="Sign out"
              aria-label="Sign out"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Mobile Drawer Navigation */}
      {mobileNavOpen && (
        <div className="no-print fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-black/50" onClick={() => setMobileNavOpen(false)} />
          <div
            className="relative w-72 max-w-[85vw] h-full flex flex-col p-4 z-10"
            style={{ backgroundColor: '#183D32', color: '#F7F1E5' }}
          >
            <div className="flex items-center justify-between pb-4 border-b border-white/10">
              <div className="flex items-center gap-2">
                <Leaf className="w-5 h-5 text-[#D4AC63]" />
                <span className="font-display text-lg font-semibold">SmartPantry</span>
              </div>
              <button type="button" onClick={() => setMobileNavOpen(false)} aria-label="Close navigation">
                <X className="w-5 h-5" />
              </button>
            </div>
            <nav className="flex-1 py-3 space-y-1 overflow-y-auto">
              {NAV_ITEMS.map(({ key, label, icon: Icon }) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => handleNavClick(key)}
                  className={`w-full flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium ${
                    activePage === key ? 'bg-[#F7F1E5] text-[#183D32] font-semibold' : 'text-[#F7F1E5]/85 hover:bg-white/10'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{label}</span>
                </button>
              ))}
            </nav>
            <button
              type="button"
              onClick={logout}
              className="mt-2 flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-white/10 text-sm"
            >
              <LogOut className="w-4 h-4" />
              Sign Out ({user?.full_name})
            </button>
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Header */}
        <header className="no-print sticky top-0 z-30 border-b border-[var(--border-subtle)] bg-[var(--bg-surface)]/95 backdrop-blur-sm px-4 sm:px-6 py-3">
          <div className="flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 flex-1 max-w-xl">
              <button
                type="button"
                onClick={() => setMobileNavOpen(true)}
                className="lg:hidden p-2 rounded-lg sp-btn-secondary"
                aria-label="Open menu"
              >
                <Menu className="w-4 h-4" />
              </button>

              <div className="relative flex-1">
                <Search className="w-4 h-4 absolute left-3 top-2.5 text-[var(--text-muted)]" />
                <input
                  ref={searchInputRef}
                  type="search"
                  value={searchQuery}
                  onFocus={() => searchResults && setSearchOpen(true)}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Global search: ingredients, recipes, groceries..."
                  className="sp-input w-full pl-9 pr-14 py-1.5 text-sm"
                />
                {!searchQuery && (
                  <kbd className="hidden sm:inline-block absolute right-2.5 top-1.5 px-1.5 py-0.5 text-[10px] font-semibold rounded border border-[var(--border-subtle)] bg-[var(--bg-subtle)] text-[var(--text-muted)]">
                    Ctrl+K
                  </kbd>
                )}

                {searchOpen && searchResults && searchQuery.trim().length > 0 && (
                  <div className="absolute left-0 right-0 mt-2 sp-card shadow-xl p-3 z-40 max-h-96 overflow-y-auto">
                    <div className="flex items-center justify-between text-xs text-[var(--text-muted)] mb-2">
                      <span>Search results for &ldquo;{searchQuery}&rdquo;</span>
                      <button type="button" onClick={() => setSearchOpen(false)} className="hover:underline">
                        Close
                      </button>
                    </div>

                    {searchResults.ingredients.length === 0 &&
                    searchResults.recipes.length === 0 &&
                    searchResults.groceries.length === 0 &&
                    searchResults.activity.length === 0 ? (
                      <p className="text-sm text-[var(--text-muted)] py-3 text-center">No matching records found.</p>
                    ) : (
                      <div className="space-y-3 text-sm">
                        {searchResults.ingredients.length > 0 && (
                          <div>
                            <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-1">
                              Pantry Ingredients
                            </div>
                            {searchResults.ingredients.map((i) => (
                              <button
                                key={i.id}
                                type="button"
                                onClick={() => {
                                  setSearchOpen(false)
                                  onNavigate('inventory', { searchTerm: i.name })
                                }}
                                className="w-full text-left px-2.5 py-1.5 rounded-lg hover:bg-[var(--bg-subtle)] flex justify-between"
                              >
                                <span className="font-medium">{i.name}</span>
                                <span className="text-xs text-[var(--text-muted)] tabular-nums">
                                  {i.quantity} {i.unit} • {i.category}
                                </span>
                              </button>
                            ))}
                          </div>
                        )}
                        {searchResults.recipes.length > 0 && (
                          <div>
                            <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-1">
                              Recipes
                            </div>
                            {searchResults.recipes.map((r) => (
                              <button
                                key={r.id}
                                type="button"
                                onClick={() => {
                                  setSearchOpen(false)
                                  onNavigate('recipes', { recipeId: r.id })
                                }}
                                className="w-full text-left px-2.5 py-1.5 rounded-lg hover:bg-[var(--bg-subtle)] flex justify-between"
                              >
                                <span className="font-medium">{r.title}</span>
                                <span className="text-xs text-[var(--text-muted)]">{r.cuisine} • {r.meal_type}</span>
                              </button>
                            ))}
                          </div>
                        )}
                        {searchResults.groceries.length > 0 && (
                          <div>
                            <div className="text-[11px] font-semibold uppercase tracking-wider text-[var(--text-muted)] mb-1">
                              Grocery List
                            </div>
                            {searchResults.groceries.map((g) => (
                              <button
                                key={g.id}
                                type="button"
                                onClick={() => {
                                  setSearchOpen(false)
                                  onNavigate('grocery')
                                }}
                                className="w-full text-left px-2.5 py-1.5 rounded-lg hover:bg-[var(--bg-subtle)] flex justify-between"
                              >
                                <span className="font-medium">{g.name}</span>
                                <span className="text-xs text-[var(--text-muted)]">
                                  {g.quantity} {g.unit} • {g.purchased ? 'Purchased' : 'Pending'}
                                </span>
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={toggleTheme}
                className="sp-btn-secondary p-2"
                title={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
                aria-label="Toggle color theme"
              >
                {theme === 'light' ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4 text-[var(--accent-gold)]" />}
              </button>

              <div className="relative">
                <button
                  type="button"
                  onClick={() => setNotifOpen((prev) => !prev)}
                  className="sp-btn-secondary p-2 relative"
                  aria-label="Notification center"
                >
                  <Bell className="w-4 h-4" />
                  {notifications.length > 0 && (
                    <span
                      className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full text-[10px] font-bold flex items-center justify-center text-[#FFFCF6]"
                      style={{
                        backgroundColor: criticalCount > 0 ? 'var(--accent-terracotta)' : 'var(--brand-forest)',
                      }}
                    >
                      {notifications.length}
                    </span>
                  )}
                </button>

                {notifOpen && (
                  <div className="absolute right-0 mt-2 w-80 sm:w-96 sp-card shadow-xl p-3.5 z-40 max-h-96 overflow-y-auto">
                    <div className="flex items-center justify-between pb-2 border-b border-[var(--border-subtle)]">
                      <span className="font-display font-semibold text-sm">Kitchen Alerts ({notifications.length})</span>
                      <div className="flex items-center gap-1.5 text-[10px]">
                        {severeOnlyCount > 0 && (
                          <span className="px-1.5 py-0.5 rounded-full bg-[var(--status-expired)] text-white font-semibold">
                            {severeOnlyCount} expired
                          </span>
                        )}
                        {warningOnlyCount > 0 && (
                          <span className="px-1.5 py-0.5 rounded-full bg-[var(--status-urgent)] text-white font-semibold">
                            {warningOnlyCount} urgent
                          </span>
                        )}
                        <button type="button" onClick={() => setNotifOpen(false)} className="text-xs text-[var(--text-muted)] ml-1">
                          Close
                        </button>
                      </div>
                    </div>
                    {notifications.length === 0 ? (
                      <p className="text-xs text-[var(--text-muted)] py-6 text-center">
                        Everything looks fresh and well-stocked!
                      </p>
                    ) : (
                      <div className="divide-y divide-[var(--border-subtle)] mt-1">
                        {notifications.map((n) => (
                          <button
                            key={n.id}
                            type="button"
                            onClick={() => {
                              setNotifOpen(false)
                              onNavigate(n.target_page)
                            }}
                            className="w-full text-left py-2.5 px-1.5 hover:bg-[var(--bg-subtle)] rounded-lg transition-colors"
                          >
                            <div className="flex items-center gap-2">
                              <span
                                className="w-2 h-2 rounded-full shrink-0"
                                style={{
                                  backgroundColor:
                                    n.severity === 'critical'
                                      ? 'var(--status-expired)'
                                      : n.severity === 'warning'
                                        ? 'var(--status-urgent)'
                                        : 'var(--status-safe)',
                                }}
                              />
                              <span className="text-xs font-semibold">{n.title}</span>
                            </div>
                            <p className="text-xs text-[var(--text-muted)] mt-0.5 pl-4">{n.description}</p>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 pb-20 md:pb-6 sm:p-6 max-w-[1440px] w-full mx-auto">{children}</main>
      </div>

      {/* Mobile Bottom Quick-Nav Bar */}
      <nav
        aria-label="Mobile quick navigation"
        className="no-print md:hidden fixed bottom-0 left-0 right-0 z-40 border-t border-[var(--border-subtle)] bg-[var(--bg-surface)]/95 backdrop-blur-sm grid grid-cols-5 px-1 py-1.5"
      >
        {NAV_ITEMS.slice(0, 5).map(({ key, label, icon: Icon }) => {
          const active = activePage === key
          const shortLabel = label.split(' ')[0]
          return (
            <button
              key={key}
              type="button"
              onClick={() => handleNavClick(key)}
              className={`flex flex-col items-center justify-center gap-0.5 py-1 rounded-lg text-[10px] font-semibold transition-colors ${
                active ? 'text-[var(--brand-forest)] bg-[var(--bg-subtle)]' : 'text-[var(--text-muted)]'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{shortLabel}</span>
            </button>
          )
        })}
      </nav>
    </div>
  )
}
