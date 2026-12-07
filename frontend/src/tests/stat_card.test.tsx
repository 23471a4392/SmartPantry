import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { StatCard } from '../components/StatCard'

describe('StatCard', () => {
  it('renders label, value, and optional sublabel', () => {
    render(<StatCard label="Utilization Rate" value="94.5%" sublabel="Consumed + donated" />)
    expect(screen.getByText('Utilization Rate')).toBeInTheDocument()
    expect(screen.getByText('94.5%')).toBeInTheDocument()
    expect(screen.getByText('Consumed + donated')).toBeInTheDocument()
  })
})
