import { describe, expect, it } from 'vitest'
import { getNavigationForRole } from './navigation'

function labelsFor(role: Parameters<typeof getNavigationForRole>[0]): string[] {
  return getNavigationForRole(role).flatMap((group) => group.items.map((item) => item.label))
}

describe('role-aware navigation', () => {
  it('limits cashier navigation to checkout and permitted history views', () => {
    const labels = labelsFor('cashier')

    expect(labels).toContain('Point of sale')
    expect(labels).toContain('Sales history')
    expect(labels).not.toContain('User management')
    expect(labels).not.toContain('Inventory')
  })

  it('shows inventory workflows to inventory managers without admin access', () => {
    const labels = labelsFor('inventory_manager')

    expect(labels).toContain('Inventory')
    expect(labels).toContain('Purchases')
    expect(labels).toContain('Wastage')
    expect(labels).not.toContain('User management')
  })
})
