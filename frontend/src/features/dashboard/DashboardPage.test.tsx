import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { DashboardPage } from './DashboardPage'

describe('DashboardPage', () => {
  it('shows unavailable metrics instead of invented business data', () => {
    render(
      <MemoryRouter>
        <DashboardPage role="manager" />
      </MemoryRouter>,
    )

    expect(screen.getByText('Sales today')).toBeInTheDocument()
    expect(screen.getByText('Transactions')).toBeInTheDocument()
    expect(screen.getAllByText('—')).toHaveLength(4)
    expect(screen.getByText(/No sales data is connected yet/)).toBeInTheDocument()
    expect(screen.getByText(/No inventory feed connected/)).toBeInTheDocument()
  })

  it('limits dashboard shortcuts to the selected preview role', () => {
    render(
      <MemoryRouter initialEntries={['/dashboard?preview=1&role=cashier']}>
        <DashboardPage role="cashier" />
      </MemoryRouter>,
    )

    expect(screen.getByRole('link', { name: /Open point of sale/ })).toHaveAttribute(
      'href',
      '/dashboard/pos?preview=1&role=cashier',
    )
    expect(screen.queryByRole('link', { name: /Manage products/ })).not.toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: /A helpful assistant/ })).not.toBeInTheDocument()
  })
})
