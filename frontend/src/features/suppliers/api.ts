import { apiRequest } from '../../api/client'

export interface Supplier {
  supplier_id: string
  supplier_code: string
  supplier_name: string
  usual_lead_time_days: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface SupplierPage {
  items: Supplier[]
  total: number
  limit: number
  offset: number
}

export interface SupplierDraft {
  supplier_code: string
  supplier_name: string
  usual_lead_time_days: number
}

export interface SupplierUpdate {
  supplier_name?: string
  usual_lead_time_days?: number
  is_active?: boolean
}

export interface PurchaseLine {
  product_sku: string
  quantity: string
  unit_cost_lkr: string
}

export interface SupplierPurchase {
  purchase_id: string
  supplier_invoice_number: string
  received_on: string
  items: PurchaseLine[]
}

export interface PurchaseHistoryPage {
  items: SupplierPurchase[]
  next_cursor: string | null
}

export interface SupplierProduct {
  product_sku: string
  purchase_count: number
  last_received_on: string
  total_quantity: string
}

export function listSuppliers(
  accessToken: string,
  filters: { search?: string; isActive?: boolean; includeInactive?: boolean },
  signal?: AbortSignal,
): Promise<SupplierPage> {
  const query = new URLSearchParams({ limit: '100' })
  if (filters.search) query.set('search', filters.search)
  if (filters.isActive !== undefined) {
    query.set('is_active', String(filters.isActive))
  }
  if (filters.includeInactive) query.set('include_inactive', 'true')
  return apiRequest(`suppliers?${query}`, {
    method: 'GET',
    accessToken,
    signal,
  })
}

export function createSupplier(
  accessToken: string,
  supplier: SupplierDraft,
): Promise<Supplier> {
  return apiRequest('suppliers', {
    method: 'POST',
    accessToken,
    body: JSON.stringify(supplier),
  })
}

export function updateSupplier(
  accessToken: string,
  supplierId: string,
  changes: SupplierUpdate,
): Promise<Supplier> {
  return apiRequest(`suppliers/${supplierId}`, {
    method: 'PATCH',
    accessToken,
    body: JSON.stringify(changes),
  })
}

export function getSupplierPurchases(
  accessToken: string,
  supplierId: string,
  signal?: AbortSignal,
  cursor?: string,
): Promise<PurchaseHistoryPage> {
  const query = new URLSearchParams({ limit: '25' })
  if (cursor) query.set('cursor', cursor)
  return apiRequest(`suppliers/${supplierId}/purchases?${query}`, {
    method: 'GET',
    accessToken,
    signal,
  })
}

export function getSupplierProducts(
  accessToken: string,
  supplierId: string,
  signal?: AbortSignal,
): Promise<SupplierProduct[]> {
  return apiRequest(`suppliers/${supplierId}/products`, {
    method: 'GET',
    accessToken,
    signal,
  })
}
