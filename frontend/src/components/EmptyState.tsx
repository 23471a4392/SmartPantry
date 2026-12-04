import { Leaf } from 'lucide-react'

interface EmptyStateProps {
  title: string
  description: string
  actionLabel?: string
  onAction?: () => void
}

export function EmptyState({ title, description, actionLabel, onAction }: EmptyStateProps) {
  return (
    <div className="py-10 px-4 text-center flex flex-col items-center">
      <div className="w-11 h-11 rounded-2xl bg-[var(--bg-subtle)] flex items-center justify-center text-[var(--brand-forest)] mb-3">
        <Leaf className="w-5 h-5" />
      </div>
      <h3 className="font-display text-lg font-semibold">{title}</h3>
      <p className="text-xs text-[var(--text-muted)] max-w-sm mt-1">{description}</p>
      {actionLabel && onAction && (
        <button type="button" onClick={onAction} className="sp-btn-secondary px-4 py-2 text-xs mt-4">
          {actionLabel}
        </button>
      )}
    </div>
  )
}
