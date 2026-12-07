interface StatCardProps {
  label: string
  value: string | number
  sublabel?: string
  valueColor?: string
}

export function StatCard({ label, value, sublabel, valueColor }: StatCardProps) {
  return (
    <div className="sp-card p-4">
      <div className="text-xs text-[var(--text-muted)]">{label}</div>
      <div
        className="font-display text-2xl font-semibold tabular-nums mt-1"
        style={valueColor ? { color: valueColor } : undefined}
      >
        {value}
      </div>
      {sublabel && <div className="text-[11px] text-[var(--text-muted)] mt-0.5">{sublabel}</div>}
    </div>
  )
}
