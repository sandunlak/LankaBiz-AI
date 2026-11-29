import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import {
  createCategory,
  listCategories,
  updateCategory,
  type Category,
} from './api'
import { CategoryPage } from './CategoryPage'

vi.mock('./api', () => ({
  createCategory: vi.fn(),
  listCategories: vi.fn(),
  updateCategory: vi.fn(),
}))

const category: Category = {
  category_id: '1',
  name: 'Pantry',
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

describe('CategoryPage', () => {
  beforeEach(() => {
    vi.mocked(listCategories).mockReset().mockResolvedValue([category])
    vi.mocked(createCategory).mockReset().mockResolvedValue({
      ...category,
      category_id: '2',
      name: 'Produce',
    })
    vi.mocked(updateCategory).mockReset().mockResolvedValue({
      ...category,
      name: 'Dry Goods',
    })
  })

  it('creates categories through the Catalog API', async () => {
    const user = userEvent.setup()
    render(
      <MemoryRouter>
        <CategoryPage accessToken="valid-token" canRead canManage />
      </MemoryRouter>,
    )

    expect(await screen.findByText('Pantry')).toBeInTheDocument()
    await user.type(screen.getByLabelText('New category'), 'Produce')
    await user.click(screen.getByRole('button', { name: 'Add category' }))

    await waitFor(() => {
      expect(createCategory).toHaveBeenCalledWith('valid-token', 'Produce')
    })
  })

  it('allows a category rename and hides writes from readers', async () => {
    const user = userEvent.setup()
    const { rerender } = render(
      <MemoryRouter>
        <CategoryPage accessToken="valid-token" canRead canManage />
      </MemoryRouter>,
    )
    expect(await screen.findByText('Pantry')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Rename' }))
    const input = screen.getByLabelText('Rename Pantry')
    await user.clear(input)
    await user.type(input, 'Dry Goods')
    await user.click(screen.getByRole('button', { name: 'Save name' }))

    await waitFor(() => {
      expect(updateCategory).toHaveBeenCalledWith('valid-token', '1', 'Dry Goods')
    })

    rerender(
      <MemoryRouter>
        <CategoryPage accessToken="valid-token" canRead canManage={false} />
      </MemoryRouter>,
    )
    expect(screen.queryByRole('button', { name: 'Add category' })).not.toBeInTheDocument()
  })
})
