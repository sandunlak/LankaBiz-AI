import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  createProduct,
  createProductPrice,
  getProductPriceHistory,
  listCategories,
  listProducts,
  updateProduct,
  type Category,
  type Product,
} from './api'
import { ProductPage } from './ProductPage'

vi.mock('./api', () => ({
  createProduct: vi.fn(),
  createProductPrice: vi.fn(),
  getProductPriceHistory: vi.fn(),
  listCategories: vi.fn(),
  listProducts: vi.fn(),
  updateProduct: vi.fn(),
}))

const category: Category = {
  category_id: '1',
  name: 'Pantry',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

const product: Product = {
  product_id: '10',
  sku: 'RICE001',
  product_name: 'Red Rice',
  category,
  unit_code: 'kg',
  reorder_level: '4.000',
  is_active: true,
  selling_price_lkr: '310.00',
  cost_price_lkr: '250.00',
  price_valid_from: '2026-01-01',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

const productPage = {
  items: [product],
  total: 1,
  limit: 100,
  offset: 0,
}

function renderProductPage(canManage = true) {
  return render(
    <MemoryRouter>
      <ProductPage accessToken="valid-token" canRead canManage={canManage} />
    </MemoryRouter>,
  )
}

describe('ProductPage', () => {
  beforeEach(() => {
    vi.mocked(listCategories).mockReset().mockResolvedValue([category])
    vi.mocked(listProducts).mockReset().mockResolvedValue(productPage)
    vi.mocked(createProduct).mockReset().mockResolvedValue(product)
    vi.mocked(createProductPrice).mockReset().mockResolvedValue({
      product_id: product.product_id,
      valid_from: '2026-01-02',
      selling_price_lkr: '320.00',
      cost_price_lkr: '255.00',
    })
    vi.mocked(getProductPriceHistory).mockReset().mockResolvedValue([
      {
        product_id: product.product_id,
        valid_from: '2026-01-01',
        selling_price_lkr: '310.00',
        cost_price_lkr: '250.00',
      },
    ])
    vi.mocked(updateProduct).mockReset().mockResolvedValue(product)
  })

  it('loads verified product data and supports searching', async () => {
    const user = userEvent.setup()
    renderProductPage()

    expect(await screen.findByText('Red Rice')).toBeInTheDocument()
    expect(screen.getByText('LKR 310.00')).toBeInTheDocument()
    await user.type(screen.getByRole('searchbox', { name: 'Search products' }), 'rice')

    await waitFor(() => {
      expect(listProducts).toHaveBeenLastCalledWith(
        'valid-token',
        { search: 'rice', includeInactive: false },
        expect.any(AbortSignal),
      )
    })
  })

  it('creates a product with validated category and price fields', async () => {
    const user = userEvent.setup()
    renderProductPage()
    await screen.findByText('Red Rice')
    await user.click(screen.getByRole('button', { name: 'Add product' }))

    await user.type(screen.getByLabelText('SKU'), 'BEAN001')
    await user.type(screen.getByLabelText('Product name'), 'Green Lentils')
    await user.selectOptions(screen.getByLabelText('Category'), '1')
    await user.selectOptions(screen.getByLabelText('Unit'), 'packet')
    await user.clear(screen.getByLabelText('Reorder level'))
    await user.type(screen.getByLabelText('Reorder level'), '5')
    await user.type(screen.getByLabelText('Selling price (LKR)'), '350.00')
    await user.type(screen.getByLabelText('Cost price (LKR)'), '300.00')
    await user.click(screen.getByRole('button', { name: 'Create product' }))

    await waitFor(() => {
      expect(createProduct).toHaveBeenCalledWith(
        'valid-token',
        expect.objectContaining({
          sku: 'BEAN001',
          product_name: 'Green Lentils',
          category_id: 1,
          unit_code: 'packet',
          reorder_level: '5',
          selling_price_lkr: '350.00',
          cost_price_lkr: '300.00',
        }),
      )
    })
  })

  it('hides write actions when the user has read-only permission', async () => {
    renderProductPage(false)

    expect(await screen.findByText('Red Rice')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Add product' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Edit' })).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Price history' })).toBeInTheDocument()
  })

  it('displays saved effective-dated price records', async () => {
    const user = userEvent.setup()
    renderProductPage(false)
    await screen.findByText('Red Rice')
    await user.click(screen.getByRole('button', { name: 'Price history' }))

    expect(await screen.findByText('Price history · Red Rice')).toBeInTheDocument()
    expect(screen.getByText('2026-01-01')).toBeInTheDocument()
    expect(getProductPriceHistory).toHaveBeenCalledWith(
      'valid-token',
      product.product_id,
      expect.any(AbortSignal),
    )
  })
})
