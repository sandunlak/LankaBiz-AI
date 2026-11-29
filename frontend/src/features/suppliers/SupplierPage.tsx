import { useCallback, useEffect, useState } from 'react'
import { Search } from 'lucide-react'
import { ApiError } from '../../api/client'
import { StatePanel } from '../../components/StatePanel'
import {
  createSupplier,
  getSupplierProducts,
  getSupplierPurchases,
  listSuppliers,
  updateSupplier,
  type Supplier,
  type SupplierProduct,
  type SupplierPurchase,
} from './api'
import { SupplierForm, type SupplierFormValue } from './SupplierForm'

interface SupplierPageProps {
  accessToken: string
  canRead: boolean
  canManage: boolean
  canReadPurchases: boolean
}

function errorMessage(error: unknown): string {
  if (error instanceof ApiError && error.status === 403) {
    return 'Your account does not have permission to view this supplier data.'
  }
  if (error instanceof ApiError && error.status === 401) {
    return 'Your sign-in has expired. Sign in again to continue.'
  }
  return error instanceof Error ? error.message : 'Supplier data could not be loaded.'
}

export function SupplierPage({
  accessToken,
  canRead,
  canManage,
  canReadPurchases,
}: SupplierPageProps) {
  const [suppliers, setSuppliers] = useState<Supplier[]>([])
  const [search, setSearch] = useState('')
  const [showInactive, setShowInactive] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [refreshKey, setRefreshKey] = useState(0)
  const [form, setForm] = useState<{ supplier?: Supplier } | undefined>()
  const [selected, setSelected] = useState<Supplier>()
  const [purchases, setPurchases] = useState<SupplierPurchase[]>([])
  const [products, setProducts] = useState<SupplierProduct[]>([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [historyLoadingMore, setHistoryLoadingMore] = useState(false)
  const [historyError, setHistoryError] = useState('')
  const [nextPurchaseCursor, setNextPurchaseCursor] = useState<string | null>(null)

  const refresh = useCallback(() => {
    setLoading(true)
    setError('')
    if (selected && canReadPurchases) {
      setHistoryLoading(true)
      setHistoryError('')
      setNextPurchaseCursor(null)
    }
    setRefreshKey((current) => current + 1)
  }, [canReadPurchases, selected])

  useEffect(() => {
    if (!canRead) return
    const controller = new AbortController()
    listSuppliers(
      accessToken,
      { search: search.trim(), includeInactive: showInactive },
      controller.signal,
    )
      .then((page) => setSuppliers(page.items))
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) setError(errorMessage(loadError))
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [accessToken, canRead, refreshKey, search, showInactive])

  useEffect(() => {
    if (!selected || !canReadPurchases) return
    const controller = new AbortController()
    Promise.all([
      getSupplierPurchases(accessToken, selected.supplier_id, controller.signal),
      getSupplierProducts(accessToken, selected.supplier_id, controller.signal),
    ])
      .then(([purchasePage, supplierProducts]) => {
        setPurchases(purchasePage.items)
        setNextPurchaseCursor(purchasePage.next_cursor)
        setProducts(supplierProducts)
      })
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) setHistoryError(errorMessage(loadError))
      })
      .finally(() => {
        if (!controller.signal.aborted) setHistoryLoading(false)
      })
    return () => controller.abort()
  }, [accessToken, canReadPurchases, selected, refreshKey])

  async function loadMorePurchases() {
    if (!selected || !nextPurchaseCursor || historyLoadingMore) return
    setHistoryLoadingMore(true)
    setHistoryError('')
    try {
      const page = await getSupplierPurchases(
        accessToken,
        selected.supplier_id,
        undefined,
        nextPurchaseCursor,
      )
      setPurchases((current) => [...current, ...page.items])
      setNextPurchaseCursor(page.next_cursor)
    } catch (loadError: unknown) {
      setHistoryError(errorMessage(loadError))
    } finally {
      setHistoryLoadingMore(false)
    }
  }

  async function handleSubmit(value: SupplierFormValue) {
    if (!form) return
    setBusy(true)
    try {
      if (value.kind === 'create') {
        await createSupplier(accessToken, value.value)
      } else if (form.supplier) {
        await updateSupplier(accessToken, form.supplier.supplier_id, value.value)
      }
      setForm(undefined)
      refresh()
    } finally {
      setBusy(false)
    }
  }

  if (!canRead) {
    return <StatePanel message="Ask an owner to grant supplier read permission." state="error" title="Supplier access is restricted" />
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="eyebrow">Retail Operations service</p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">Suppliers</h1>
          <p className="mt-1 text-sm text-muted">
            Manage supplier records and review purchase history where available.
          </p>
        </div>
        {canManage && (
          <button
            className="w-fit rounded-xl bg-leaf px-4 py-2.5 text-sm font-semibold text-white hover:bg-leaf-dark"
            onClick={() => setForm({})}
            type="button"
          >
            Add supplier
          </button>
        )}
      </header>

      {form && canManage && (
        <SupplierForm
          busy={busy}
          key={form.supplier?.supplier_id ?? 'new'}
          onCancel={() => setForm(undefined)}
          onSubmit={handleSubmit}
          supplier={form.supplier}
        />
      )}

      <section aria-label="Supplier search and filters" className="surface-card p-4 sm:p-5">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <label className="relative min-w-0 flex-1">
            <span className="sr-only">Search suppliers</span>
            <Search aria-hidden="true" className="absolute top-1/2 left-3 -translate-y-1/2 text-muted" size={17} />
            <input
              className="field-control py-2.5 pr-3 pl-10 text-sm"
              onChange={(event) => {
                setLoading(true)
                setError('')
                setSearch(event.target.value)
              }}
              placeholder="Search supplier code or name"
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
            Include inactive suppliers
          </label>
          <span className="text-sm text-muted">{suppliers.length} shown</span>
        </div>
      </section>

      {loading ? (
        <StatePanel message="Loading supplier records." state="loading" title="Loading suppliers" />
      ) : error ? (
        <StatePanel message={error} onRetry={refresh} state="error" title="Could not load suppliers" />
      ) : suppliers.length === 0 ? (
        <StatePanel
          message={search ? 'Try another supplier code or name.' : 'Supplier records will appear here when added.'}
          state="empty"
          title={search ? 'No matching suppliers' : 'No suppliers in this directory'}
        />
      ) : (
        <section aria-label="Supplier results" className="surface-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[700px] border-collapse text-left text-sm">
              <thead className="bg-[#f7f9f6] text-xs font-semibold tracking-wide text-muted uppercase">
                <tr>
                  <th className="px-4 py-3">Supplier</th>
                  <th className="px-4 py-3">Usual lead time</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">History</th>
                  {canManage && <th className="px-4 py-3">Actions</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {suppliers.map((supplier) => (
                  <tr key={supplier.supplier_id}>
                    <td className="px-4 py-4">
                      <span className="block font-semibold text-ink">{supplier.supplier_name}</span>
                      <span className="mt-1 block text-xs text-muted">{supplier.supplier_code}</span>
                    </td>
                    <td className="px-4 py-4 text-ink">{supplier.usual_lead_time_days} days</td>
                    <td className="px-4 py-4">
                      <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${supplier.is_active ? 'bg-[#eaf4ed] text-leaf-dark' : 'bg-[#f2f2ef] text-muted'}`}>
                        {supplier.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <button
                        className="text-sm font-semibold text-leaf hover:text-leaf-dark"
                        onClick={() => {
                          setSelected(supplier)
                          setHistoryLoading(true)
                          setHistoryError('')
                          setNextPurchaseCursor(null)
                          setPurchases([])
                          setProducts([])
                        }}
                        type="button"
                      >
                        View purchase history
                      </button>
                    </td>
                    {canManage && (
                      <td className="px-4 py-4">
                        <button
                          className="rounded-lg border border-line px-2.5 py-1.5 text-xs font-semibold text-ink hover:bg-canvas"
                          onClick={() => setForm({ supplier })}
                          type="button"
                        >
                          Edit
                        </button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {selected && (
        <section aria-labelledby="supplier-history-heading" className="surface-card p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="eyebrow">Supplier record</p>
              <h2 className="mt-1 text-lg font-semibold text-ink" id="supplier-history-heading">
                Purchase history · {selected.supplier_name}
              </h2>
              <p className="mt-1 text-xs text-muted">{selected.supplier_code}</p>
            </div>
            <button
              className="rounded-lg border border-line px-3 py-2 text-sm font-medium text-muted hover:bg-canvas"
              onClick={() => {
                setSelected(undefined)
                setHistoryLoading(false)
                setHistoryError('')
                setNextPurchaseCursor(null)
                setPurchases([])
                setProducts([])
              }}
              type="button"
            >
              Close history
            </button>
          </div>

          {!canReadPurchases ? (
            <p className="mt-4 rounded-lg bg-canvas px-4 py-3 text-sm text-muted">
              Your account can view supplier details but does not have purchase-history permission.
            </p>
          ) : historyLoading ? (
            <div className="mt-4"><StatePanel message="Loading received purchases." state="loading" title="Loading history" /></div>
          ) : historyError ? (
            <div className="mt-4">
              <StatePanel
                message={historyError}
                onRetry={() => {
                  if (nextPurchaseCursor) {
                    void loadMorePurchases()
                  } else {
                    refresh()
                  }
                }}
                state="error"
                title="Could not load purchase history"
              />
            </div>
          ) : (
            <div className="mt-5 space-y-5">
              <section aria-label="Products previously purchased from this supplier">
                <h3 className="text-sm font-semibold text-ink">Products in recorded purchases</h3>
                {products.length === 0 ? (
                  <p className="mt-2 text-sm text-muted">No purchase-line history is available for this supplier.</p>
                ) : (
                  <ul className="mt-3 flex flex-wrap gap-2">
                    {products.map((product) => (
                      <li className="rounded-lg bg-canvas px-3 py-2 text-xs text-ink" key={product.product_sku}>
                        <span className="font-semibold">{product.product_sku}</span>
                        <span className="ml-2 text-muted">{product.purchase_count} receipts · total qty {product.total_quantity}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section aria-label="Received purchase history">
                <h3 className="text-sm font-semibold text-ink">Received purchases</h3>
                {purchases.length === 0 ? (
                  <p className="mt-2 text-sm text-muted">No received purchases are available for this supplier.</p>
                ) : (
                  <div className="mt-3 divide-y divide-line rounded-xl border border-line">
                    {purchases.map((purchase) => (
                      <article className="p-4" key={purchase.purchase_id}>
                        <div className="flex flex-wrap justify-between gap-2">
                          <span className="text-sm font-semibold text-ink">{purchase.supplier_invoice_number}</span>
                          <time className="text-xs text-muted" dateTime={purchase.received_on}>{purchase.received_on}</time>
                        </div>
                        <ul className="mt-2 space-y-1">
                          {purchase.items.map((line) => (
                            <li className="flex justify-between gap-3 text-xs text-muted" key={`${purchase.purchase_id}-${line.product_sku}`}>
                              <span>{line.product_sku} · {line.quantity}</span>
                              <span>LKR {line.unit_cost_lkr} / unit</span>
                            </li>
                          ))}
                        </ul>
                      </article>
                    ))}
                  </div>
                )}
                {nextPurchaseCursor && (
                  <button
                    className="mt-3 rounded-lg border border-line px-3 py-2 text-sm font-medium text-ink hover:bg-canvas disabled:opacity-60"
                    disabled={historyLoadingMore}
                    onClick={() => void loadMorePurchases()}
                    type="button"
                  >
                    {historyLoadingMore ? 'Loading older purchases…' : 'Load older purchases'}
                  </button>
                )}
              </section>
            </div>
          )}
        </section>
      )}
    </div>
  )
}
