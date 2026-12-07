import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { ExpiryBadge } from '../components/ExpiryBadge'
import { ExpiryInfo } from '../types'

describe('ExpiryBadge indicator colors', () => {
  const variants: ExpiryInfo[] = [
    { bucket: 'expired', status_label: 'Expired 2d ago', indicator_color: 'red', days_remaining: -2, priority_score: 102, is_urgent: true, is_expired: true },
    { bucket: 'within_3_days', status_label: 'Expires in 2d', indicator_color: 'orange', days_remaining: 2, priority_score: 79, is_urgent: true, is_expired: false },
    { bucket: 'within_7_days', status_label: 'Expires in 6d', indicator_color: 'yellow', days_remaining: 6, priority_score: 48, is_urgent: false, is_expired: false },
    { bucket: 'safe', status_label: '40d remaining', indicator_color: 'green', days_remaining: 40, priority_score: 5, is_urgent: false, is_expired: false },
  ]

  it('renders all expiry status labels accurately', () => {
    render(
      <div>
        {variants.map((info) => (
          <ExpiryBadge key={info.bucket} info={info} />
        ))}
      </div>
    )
    expect(screen.getByText('Expired 2d ago')).toBeInTheDocument()
    expect(screen.getByText('Expires in 2d')).toBeInTheDocument()
    expect(screen.getByText('Expires in 6d')).toBeInTheDocument()
    expect(screen.getByText('40d remaining')).toBeInTheDocument()
  })
})
