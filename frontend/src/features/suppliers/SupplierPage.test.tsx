import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  createSupplier,
  getSupplierProducts,
  getSupplierPurchases,
  listSuppliers,
  updateSupplier,
  type Supplier,
} from './api'
import { SupplierPage } from './SupplierPage'

vi.mock('./api', () => ({
  createSupplier: vi.fn(),
  getSupplierProducts: vi.fn(),
  getSupplierPurchases: vi.fn(),
  listSuppliers: vi.fn(),
  updateSupplier: vi.fn(),
}))

const supplier: Supplier = {
  supplier_id: '4',
  supplier_code: 'SUP-004',
  supplier_name: 'Example Wholesale',
  usual_lead_time_days: 3,
  is_active: true,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

function renderSupplierPage(canManage = true) {
  return render(
    <MemoryRouter>
      <SupplierPage
        accessToken="valid-token"
        canRead
        canManage={canManage}
        canReadPurchases
      />
    </MemoryRouter>,
  )
}

describe('SupplierPage', () => {
  beforeEach(() => {
    vi.mocked(listSuppliers).mockReset().mockResolvedValue({
      items: [supplier],
      total: 1,
      limit: 100,
      offset: 0,
    })
    vi.mocked(createSupplier).mockReset().mockResolvedValue(supplier)
    vi.mocked(updateSupplier).mockReset().mockResolvedValue(supplier)
    vi.mocked(getSupplierProducts).mockReset().mockResolvedValue([
      {
        product_sku: 'RICE001',
        purchase_count: 2,
        last_received_on: '2026-05-01',
        total_quantity: '24.000',
      },
    ])
    vi.mocked(getSupplierPurchases).mockReset().mockResolvedValue({
      items: [
        {
          purchase_id: '8',
          supplier_invoice_number: 'INV-8',
          received_on: '2026-05-01',
          items: [
            {
              product_sku: 'RICE001',
              quantity: '12.000',
              unit_cost_lkr: '250.00',
            },
          ],
        },
      ],
      next_cursor: null,
    })
  })

  it('shows supplier purchase and product history from the API', async () => {
    const user = userEvent.setup()
    renderSupplierPage()
    expect(await screen.findByText('Example Wholesale')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'View purchase history' }))

    expect(await screen.findByText('INV-8')).toBeInTheDocument()
    expect(screen.getAllByText(/RICE001/)).toHaveLength(2)
    expect(getSupplierPurchases).toHaveBeenCalledWith(
      'valid-token',
      supplier.supplier_id,
      expect.any(AbortSignal),
    )
  })

  it('loads older supplier purchases using the returned cursor', async () => {
    const user = userEvent.setup()
    vi.mocked(getSupplierPurchases)
      .mockResolvedValueOnce({
        items: [
          {
            purchase_id: '8',
            supplier_invoice_number: 'INV-8',
            received_on: '2026-05-01',
            items: [],
          },
        ],
        next_cursor: 'older-page',
      })
      .mockResolvedValueOnce({
        items: [
          {
            purchase_id: '7',
            supplier_invoice_number: 'INV-7',
            received_on: '2026-04-30',
            items: [],
          },
        ],
        next_cursor: null,
      })
    renderSupplierPage()
    await screen.findByText('Example Wholesale')
    await user.click(screen.getByRole('button', { name: 'View purchase history' }))
    expect(await screen.findByText('INV-8')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Load older purchases' }))

    expect(await screen.findByText('INV-7')).toBeInTheDocument()
    expect(getSupplierPurchases).toHaveBeenLastCalledWith(
      'valid-token',
      supplier.supplier_id,
      undefined,
      'older-page',
    )
    expect(screen.queryByRole('button', { name: 'Load older purchases' })).not.toBeInTheDocument()
  })

  it('creates a supplier without requiring unsupported contact details', async () => {
    const user = userEvent.setup()
    renderSupplierPage()
    await screen.findByText('Example Wholesale')
    await user.click(screen.getByRole('button', { name: 'Add supplier' }))
    await user.type(screen.getByLabelText('Supplier code'), 'SUP-NEW')
    await user.type(screen.getByLabelText('Supplier name'), 'New Market Supplier')
    await user.clear(screen.getByLabelText('Usual lead time (days)'))
    await user.type(screen.getByLabelText('Usual lead time (days)'), '6')
    await user.click(screen.getByRole('button', { name: 'Create supplier' }))

    await waitFor(() => {
      expect(createSupplier).toHaveBeenCalledWith('valid-token', {
        supplier_code: 'SUP-NEW',
        supplier_name: 'New Market Supplier',
        usual_lead_time_days: 6,
      })
    })
    expect(screen.queryByLabelText(/email|phone|address/i)).not.toBeInTheDocument()
  })

  it('does not expose supplier write actions for read-only accounts', async () => {
    renderSupplierPage(false)

    expect(await screen.findByText('Example Wholesale')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Add supplier' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Edit' })).not.toBeInTheDocument()
  })
})
