import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search, Tag } from 'lucide-react'
import { ApiError } from '../../api/client'
import { StatePanel } from '../../components/StatePanel'
import {
  createProduct,
  createProductPrice,
  getProductPriceHistory,
  listCategories,
  listProducts,
  updateProduct,
  type Category,
  type Product,
  type ProductPrice,
} from './api'
import { ProductForm, type ProductFormValue } from './ProductForm'

interface ProductPageProps {
  accessToken: string
  canRead: boolean
  canManage: boolean
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiError && error.status === 403) {
    return 'Your account does not have permission to view this catalogue.'
  }
  if (error instanceof ApiError && error.status === 401) {
    return 'Your sign-in has expired. Sign in again to continue.'
  }
  return error instanceof Error ? error.message : 'The catalogue could not be loaded.'
}

export function ProductPage({ accessToken, canRead, canManage }: ProductPageProps) {
  const [products, setProducts] = useState<Product[]>([])
  const [categories, setCategories] = useState<Category[]>([])
  const [search, setSearch] = useState('')
  const [showInactive, setShowInactive] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [form, setForm] = useState<
    | { mode: 'create' }
    | { mode: 'update' | 'price'; product: Product }
    | undefined
  >()
  const [historyProduct, setHistoryProduct] = useState<Product>()
  const [priceHistory, setPriceHistory] = useState<ProductPrice[]>([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [historyError, setHistoryError] = useState('')

  const refresh = useCallback(() => {
    setLoading(true)
    setError('')
    setRefreshKey((current) => current + 1)
  }, [])

  function retryPriceHistory() {
    setHistoryLoading(true)
    setHistoryError('')
    setRefreshKey((current) => current + 1)
  }

  useEffect(() => {
    if (!canRead) return
    const controller = new AbortController()
    Promise.all([
      listCategories(accessToken, controller.signal),
      listProducts(
        accessToken,
        { search: search.trim(), includeInactive: showInactive },
        controller.signal,
      ),
    ])
      .then(([nextCategories, page]) => {
        setCategories(nextCategories)
        setProducts(page.items)
      })
      .catch((loadError: unknown) => {
        if (controller.signal.aborted) return
        setError(errorMessage(loadError))
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [accessToken, canRead, refreshKey, search, showInactive])

  useEffect(() => {
    if (!historyProduct) return
    const controller = new AbortController()
    getProductPriceHistory(
      accessToken,
      historyProduct.product_id,
      controller.signal,
    )
      .then(setPriceHistory)
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) setHistoryError(errorMessage(loadError))
      })
      .finally(() => {
        if (!controller.signal.aborted) setHistoryLoading(false)
      })
    return () => controller.abort()
  }, [accessToken, historyProduct, refreshKey])

  async function handleSubmit(value: ProductFormValue) {
    if (!form) return
    setBusy(true)
    try {
      if (value.kind === 'create') {
        await createProduct(accessToken, value.value)
      } else if (value.kind === 'update') {
        if (form.mode !== 'update') return
        await updateProduct(accessToken, form.product.product_id, value.value)
      } else {
        if (form.mode !== 'price') return
        await createProductPrice(accessToken, form.product.product_id, value.value)
      }
      setForm(undefined)
      refresh()
    } finally {
      setBusy(false)
    }
  }

  if (!canRead) {
    return (
      <StatePanel
        message="Ask an owner or manager to grant the catalogue read permission."
        state="error"
        title="Catalogue access is restricted"
      />
    )
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="eyebrow">Catalog service</p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">Products</h1>
          <p className="mt-1 text-sm text-muted">
            Maintain product identity, category, reorder levels and effective-dated prices.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            className="inline-flex items-center gap-2 rounded-xl border border-line bg-white px-3.5 py-2.5 text-sm font-semibold text-ink hover:border-[#cbded0]"
            to="/dashboard/categories"
          >
            <Tag aria-hidden="true" size={16} />
            Categories
          </Link>
          {canManage && (
            <button
              className="rounded-xl bg-leaf px-4 py-2.5 text-sm font-semibold text-white hover:bg-leaf-dark"
              onClick={() => setForm({ mode: 'create' })}
              type="button"
            >
              Add product
            </button>
          )}
        </div>
      </header>

      {form && canManage && (
        <ProductForm
          busy={busy}
          categories={categories}
          key={`${form.mode}-${'product' in form ? form.product.product_id : 'new'}`}
          mode={form.mode}
          onCancel={() => setForm(undefined)}
          onSubmit={handleSubmit}
          product={'product' in form ? form.product : undefined}
        />
      )}

      {historyProduct && (
        <section aria-labelledby="product-price-history-heading" className="surface-card p-5 sm:p-6">
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="eyebrow">Append-only records</p>
              <h2 className="mt-1 text-lg font-semibold text-ink" id="product-price-history-heading">
                Price history · {historyProduct.product_name}
              </h2>
            </div>
            <button
              className="rounded-lg border border-line px-3 py-2 text-sm font-medium text-muted hover:bg-canvas"
              onClick={() => {
                setHistoryProduct(undefined)
                setPriceHistory([])
                setHistoryError('')
                setHistoryLoading(false)
              }}
              type="button"
            >
              Close history
            </button>
          </div>
          {historyLoading ? (
            <div className="mt-4"><StatePanel message="Loading saved price entries." state="loading" title="Loading price history" /></div>
          ) : historyError ? (
            <div className="mt-4"><StatePanel message={historyError} onRetry={retryPriceHistory} state="error" title="Could not load price history" /></div>
          ) : priceHistory.length === 0 ? (
            <p className="mt-4 text-sm text-muted">No saved price entries are available.</p>
          ) : (
            <div className="mt-4 overflow-x-auto">
              <table className="w-full min-w-[440px] border-collapse text-left text-sm">
                <thead className="text-xs font-semibold tracking-wide text-muted uppercase">
                  <tr>
                    <th className="py-2">Effective from</th>
                    <th className="py-2">Selling price</th>
                    <th className="py-2">Cost price</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {priceHistory.map((price) => (
                    <tr key={price.valid_from}>
                      <td className="py-3">{price.valid_from}</td>
                      <td className="py-3">LKR {price.selling_price_lkr}</td>
                      <td className="py-3">LKR {price.cost_price_lkr}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      <section aria-label="Product search and filters" className="surface-card p-4 sm:p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <label className="relative min-w-0 flex-1">
            <span className="sr-only">Search products</span>
            <Search aria-hidden="true" className="absolute top-1/2 left-3 -translate-y-1/2 text-muted" size={17} />
            <input
              className="field-control py-2.5 pr-3 pl-10 text-sm"
              onChange={(event) => {
                setLoading(true)
                setError('')
                setSearch(event.target.value)
              }}
              placeholder="Search by SKU or product name"
              type="search"
              value={search}
            />
          </label>
          <label className="inline-flex items-center gap-2 text-sm text-muted">
            <input
              checked={showInactive}
              className="size-4 accent-leaf"
              onChange={(event) => {
                setLoading(true)
                setError('')
                setShowInactive(event.target.checked)
              }}
              type="checkbox"
            />
            Include inactive products
          </label>
          <span className="text-sm text-muted">{products.length} shown</span>
        </div>
      </section>

      {loading ? (
        <StatePanel message="Loading products and categories." state="loading" title="Loading catalogue" />
      ) : error ? (
        <StatePanel message={error} onRetry={refresh} state="error" title="Could not load products" />
      ) : products.length === 0 ? (
        <StatePanel
          message={search ? 'Try another SKU or product name.' : 'Products will appear here when they are added.'}
          state="empty"
          title={search ? 'No matching products' : 'No products in this catalogue'}
        >
          {canManage && !search && (
            <button
              className="rounded-lg bg-leaf px-3 py-2 text-sm font-semibold text-white"
              onClick={() => setForm({ mode: 'create' })}
              type="button"
            >
              Add the first product
            </button>
          )}
        </StatePanel>
      ) : (
        <section aria-label="Product results" className="surface-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] border-collapse text-left text-sm">
              <thead className="bg-[#f7f9f6] text-xs font-semibold tracking-wide text-muted uppercase">
                <tr>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Category / unit</th>
                  <th className="px-4 py-3">Selling / cost (LKR)</th>
                  <th className="px-4 py-3">Reorder level</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {products.map((product) => (
                  <tr key={product.product_id}>
                    <td className="px-4 py-4">
                      <span className="block font-semibold text-ink">{product.product_name}</span>
                      <span className="mt-1 block text-xs text-muted">{product.sku}</span>
                    </td>
                    <td className="px-4 py-4 text-ink">
                      {product.category.name}
                      <span className="mt-1 block text-xs text-muted">{product.unit_code}</span>
                    </td>
                    <td className="px-4 py-4 text-ink">
                      {product.selling_price_lkr === null ? '—' : `LKR ${product.selling_price_lkr}`}
                      <span className="mt-1 block text-xs text-muted">
                        Cost: {product.cost_price_lkr === null ? '—' : `LKR ${product.cost_price_lkr}`}
                      </span>
                    </td>
                    <td className="px-4 py-4 text-ink">{product.reorder_level}</td>
                    <td className="px-4 py-4">
                      <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${product.is_active ? 'bg-[#eaf4ed] text-leaf-dark' : 'bg-[#f2f2ef] text-muted'}`}>
                        {product.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <div className="flex flex-wrap gap-2">
                        {canManage && (
                          <>
                        <div className="flex gap-2">
                          <button
                            className="rounded-lg border border-line px-2.5 py-1.5 text-xs font-semibold text-ink hover:bg-canvas"
                            onClick={() => setForm({ mode: 'update', product })}
                            type="button"
                          >
                            Edit
                          </button>
                          <button
                            className="rounded-lg border border-line px-2.5 py-1.5 text-xs font-semibold text-ink hover:bg-canvas"
                            onClick={() => setForm({ mode: 'price', product })}
                            type="button"
                          >
                            Add price
                          </button>
                        </div>
                          </>
                        )}
                        <button
                          className="rounded-lg border border-line px-2.5 py-1.5 text-xs font-semibold text-ink hover:bg-canvas"
                          onClick={() => {
                            setHistoryProduct({ ...product })
                            setPriceHistory([])
                            setHistoryLoading(true)
                            setHistoryError('')
                          }}
                          type="button"
                        >
                          Price history
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  )
}
