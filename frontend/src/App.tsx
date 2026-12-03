import React, { useState } from 'react'
import { AuthScreen } from './components/AuthScreen'
import { LayoutShell } from './components/LayoutShell'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ThemeProvider } from './context/ThemeContext'
import { ToastProvider } from './context/ToastContext'
import { ActivityPage } from './pages/ActivityPage'
import { AnalyticsPage } from './pages/AnalyticsPage'
import { DashboardPage } from './pages/DashboardPage'
import { ExpiryPage } from './pages/ExpiryPage'
import { GroceryPage } from './pages/GroceryPage'
import { HouseholdPage } from './pages/HouseholdPage'
import { InventoryPage } from './pages/InventoryPage'
import { MealPlannerPage } from './pages/MealPlannerPage'
import { RecipesPage } from './pages/RecipesPage'
import { SettingsPage } from './pages/SettingsPage'
import { PageKey } from './types'

class AppErrorBoundary extends React.Component<
  { children: React.ReactNode },
  { hasError: boolean; message: string }
> {
  constructor(props: { children: React.ReactNode }) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, message: error.message }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center p-6 bg-[var(--bg-canvas)] text-[var(--text-primary)]">
          <div className="sp-card max-w-md w-full p-6 text-center space-y-3">
            <h2 className="font-display text-xl font-semibold">Something went wrong</h2>
            <p className="text-sm text-[var(--text-muted)]">{this.state.message}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="sp-btn-primary px-4 py-2 text-sm"
            >
              Reload SmartPantry
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}

function SmartPantryWorkspace() {
  const { user, loading } = useAuth()
  const [activePage, setActivePage] = useState<PageKey>('dashboard')
  const [recipeFocusId, setRecipeFocusId] = useState<number | null>(null)
  const [inventorySearch, setInventorySearch] = useState<string>('')

  const handleNavigate = (page: PageKey, extra?: { recipeId?: number; searchTerm?: string }) => {
    setRecipeFocusId(extra?.recipeId ?? null)
    setInventorySearch(extra?.searchTerm ?? '')
    setActivePage(page)
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[var(--bg-canvas)] text-[var(--text-muted)] text-sm">
        Loading SmartPantry workspace...
      </div>
    )
  }

  if (!user) {
    return <AuthScreen />
  }

  return (
    <LayoutShell activePage={activePage} onNavigate={handleNavigate}>
      {activePage === 'dashboard' && <DashboardPage onNavigate={handleNavigate} />}
      {activePage === 'inventory' && <InventoryPage initialSearch={inventorySearch} />}
      {activePage === 'expiry' && <ExpiryPage />}
      {activePage === 'recipes' && <RecipesPage initialRecipeId={recipeFocusId} />}
      {activePage === 'grocery' && <GroceryPage />}
      {activePage === 'planner' && <MealPlannerPage />}
      {activePage === 'analytics' && <AnalyticsPage />}
      {activePage === 'activity' && <ActivityPage />}
      {activePage === 'household' && <HouseholdPage />}
      {activePage === 'settings' && <SettingsPage />}
    </LayoutShell>
  )
}

export default function App() {
  return (
    <AppErrorBoundary>
      <ThemeProvider>
        <ToastProvider>
          <AuthProvider>
            <SmartPantryWorkspace />
          </AuthProvider>
        </ToastProvider>
      </ThemeProvider>
    </AppErrorBoundary>
  )
}
