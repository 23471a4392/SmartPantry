import { ExpiryInfo } from '../types'

const COLOR_STYLES: Record<ExpiryInfo['indicator_color'], { bg: string; fg: string; dot: string }> = {
  red: { bg: 'rgba(184, 59, 59, 0.13)', fg: 'var(--status-expired)', dot: '#B83B3B' },
  orange: { bg: 'rgba(217, 119, 36, 0.14)', fg: 'var(--status-urgent)', dot: '#D97724' },
  yellow: { bg: 'rgba(212, 172, 99, 0.2)', fg: 'var(--status-upcoming)', dot: '#C49735' },
  green: { bg: 'rgba(46, 111, 78, 0.13)', fg: 'var(--status-safe)', dot: '#2E6F4E' },
}

export function ExpiryBadge({ info }: { info: ExpiryInfo }) {
  const style = COLOR_STYLES[info.indicator_color] || COLOR_STYLES.green
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold whitespace-nowrap"
      style={{ backgroundColor: style.bg, color: style.fg }}
    >
      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: style.dot }} />
      {info.status_label}
    </span>
  )
}
