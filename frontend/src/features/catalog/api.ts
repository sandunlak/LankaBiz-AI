import { apiRequest } from '../../api/client'

export interface Category {
  category_id: string
  name: string
  created_at: string
  updated_at: string
}

export interface Product {
  product_id: string
  sku: string
  product_name: string
  category: Category
  unit_code: 'kg' | 'packet' | 'each'
  reorder_level: string
  is_active: boolean
  selling_price_lkr: string | null
  cost_price_lkr: string | null
  price_valid_from: string | null
  created_at: string
  updated_at: string
}

export interface ProductPage {
  items: Product[]
  total: number
  limit: number
  offset: number
}

export interface ProductDraft {
  sku: string
  product_name: string
  category_id: number
  unit_code: Product['unit_code']
  reorder_level: string
  selling_price_lkr: string
  cost_price_lkr: string
}

export interface ProductUpdate {
  product_name?: string
  category_id?: number
  unit_code?: Product['unit_code']
  reorder_level?: string
  is_active?: boolean
}

export interface ProductPriceDraft {
  selling_price_lkr: string
  cost_price_lkr: string
  valid_from: string
}

export interface ProductPrice {
  product_id: string
  valid_from: string
  selling_price_lkr: string
  cost_price_lkr: string
}

export function listCategories(
  accessToken: string,
  signal?: AbortSignal,
): Promise<Category[]> {
  return apiRequest('categories', { method: 'GET', accessToken, signal })
}

export function createCategory(
  accessToken: string,
  name: string,
): Promise<Category> {
  return apiRequest('categories', {
    method: 'POST',
    accessToken,
    body: JSON.stringify({ name }),
  })
}

export function updateCategory(
  accessToken: string,
  categoryId: string,
  name: string,
): Promise<Category> {
  return apiRequest(`categories/${categoryId}`, {
    method: 'PATCH',
    accessToken,
    body: JSON.stringify({ name }),
  })
}

export function listProducts(
  accessToken: string,
  filters: { search?: string; isActive?: boolean; includeInactive?: boolean },
  signal?: AbortSignal,
): Promise<ProductPage> {
  const query = new URLSearchParams({ limit: '100' })
  if (filters.search) query.set('search', filters.search)
  if (filters.isActive !== undefined) {
    query.set('is_active', String(filters.isActive))
  }
  if (filters.includeInactive) query.set('include_inactive', 'true')
  return apiRequest(`products?${query}`, {
    method: 'GET',
    accessToken,
    signal,
  })
}

export function createProduct(
  accessToken: string,
  product: ProductDraft,
): Promise<Product> {
  return apiRequest('products', {
    method: 'POST',
    accessToken,
    body: JSON.stringify(product),
  })
}

export function updateProduct(
  accessToken: string,
  productId: string,
  changes: ProductUpdate,
): Promise<Product> {
  return apiRequest(`products/${productId}`, {
    method: 'PATCH',
    accessToken,
    body: JSON.stringify(changes),
  })
}

export function createProductPrice(
  accessToken: string,
  productId: string,
  price: ProductPriceDraft,
): Promise<ProductPrice> {
  return apiRequest(`products/${productId}/prices`, {
    method: 'POST',
    accessToken,
    body: JSON.stringify(price),
  })
}

export function getProductPriceHistory(
  accessToken: string,
  productId: string,
  signal?: AbortSignal,
): Promise<ProductPrice[]> {
  return apiRequest(`products/${productId}/prices`, {
    method: 'GET',
    accessToken,
    signal,
  })
}
