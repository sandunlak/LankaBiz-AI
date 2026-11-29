import { useState, type FormEvent } from 'react'
import type {
  Category,
  Product,
  ProductDraft,
  ProductPriceDraft,
  ProductUpdate,
} from './api'

export type ProductFormValue =
  | { kind: 'create'; value: ProductDraft }
  | { kind: 'update'; value: ProductUpdate }
  | { kind: 'price'; value: ProductPriceDraft }

interface ProductFormProps {
  categories: Category[]
  mode: 'create' | 'update' | 'price'
  product?: Product
  busy: boolean
  error?: string
  onCancel: () => void
  onSubmit: (value: ProductFormValue) => Promise<void>
}

function localDate(): string {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}

export function ProductForm({
  categories,
  mode,
  product,
  busy,
  error,
  onCancel,
  onSubmit,
}: ProductFormProps) {
  const [formError, setFormError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')
    const formData = new FormData(event.currentTarget)

    try {
      if (mode === 'price' && product) {
        await onSubmit({
          kind: 'price',
          value: {
            selling_price_lkr: String(formData.get('selling_price_lkr')),
            cost_price_lkr: String(formData.get('cost_price_lkr')),
            valid_from: String(formData.get('valid_from')),
          },
        })
      } else if (mode === 'update' && product) {
        await onSubmit({
          kind: 'update',
          value: {
            product_name: String(formData.get('product_name')).trim(),
            category_id: Number(formData.get('category_id')),
            unit_code: String(formData.get('unit_code')) as Product['unit_code'],
            reorder_level: String(formData.get('reorder_level')),
            is_active: formData.get('is_active') === 'on',
          },
        })
      } else {
        await onSubmit({
          kind: 'create',
          value: {
            sku: String(formData.get('sku')).trim(),
            product_name: String(formData.get('product_name')).trim(),
            category_id: Number(formData.get('category_id')),
            unit_code: String(formData.get('unit_code')) as Product['unit_code'],
            reorder_level: String(formData.get('reorder_level')),
            selling_price_lkr: String(formData.get('selling_price_lkr')),
            cost_price_lkr: String(formData.get('cost_price_lkr')),
          },
        })
      }
    } catch (submitError) {
      setFormError(
        submitError instanceof Error
          ? submitError.message
          : 'Could not save product. Please try again.',
      )
    }
  }

  const heading =
    mode === 'create'
      ? 'Add a product'
      : mode === 'price'
        ? `Add price for ${product?.sku}`
        : `Edit ${product?.sku}`

  return (
    <section aria-labelledby="product-form-heading" className="surface-card p-5 sm:p-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="eyebrow">{mode === 'price' ? 'Effective-dated pricing' : 'Catalogue details'}</p>
          <h2 className="mt-1 text-lg font-semibold text-ink" id="product-form-heading">
            {heading}
          </h2>
        </div>
        <button
          className="rounded-lg border border-line px-3 py-2 text-sm font-medium text-muted hover:bg-canvas"
          onClick={onCancel}
          type="button"
        >
          Close
        </button>
      </div>

      <form className="mt-5 grid gap-4 sm:grid-cols-2" onSubmit={handleSubmit}>
        {mode !== 'price' && (
          <>
            {mode === 'create' ? (
              <label className="text-sm font-medium text-ink">
                SKU
                <input className="field-control mt-1.5 px-3 py-2.5" name="sku" required maxLength={64} />
              </label>
            ) : (
              <label className="text-sm font-medium text-ink">
                SKU
                <input className="field-control mt-1.5 bg-canvas px-3 py-2.5" value={product?.sku ?? ''} readOnly />
                <span className="mt-1 block text-xs font-normal text-muted">SKU is an immutable reference.</span>
              </label>
            )}
            <label className="text-sm font-medium text-ink">
              Product name
              <input
                className="field-control mt-1.5 px-3 py-2.5"
                defaultValue={product?.product_name ?? ''}
                name="product_name"
                required
                maxLength={200}
              />
            </label>
            <label className="text-sm font-medium text-ink">
              Category
              <select
                className="field-control mt-1.5 px-3 py-2.5"
                defaultValue={product?.category.category_id ?? ''}
                name="category_id"
                required
              >
                <option disabled value="">Choose category</option>
                {categories.map((category) => (
                  <option key={category.category_id} value={category.category_id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-sm font-medium text-ink">
              Unit
              <select
                className="field-control mt-1.5 px-3 py-2.5"
                defaultValue={product?.unit_code ?? 'each'}
                name="unit_code"
              >
                <option value="each">Each</option>
                <option value="kg">Kilogram (kg)</option>
                <option value="packet">Packet</option>
              </select>
            </label>
            <label className="text-sm font-medium text-ink">
              Reorder level
              <input
                className="field-control mt-1.5 px-3 py-2.5"
                defaultValue={product?.reorder_level ?? '0'}
                min="0"
                name="reorder_level"
                required
                step="0.001"
                type="number"
              />
            </label>
            {mode === 'update' && (
              <label className="flex items-center gap-2 self-end pb-3 text-sm font-medium text-ink">
                <input
                  className="size-4 accent-leaf"
                  defaultChecked={product?.is_active ?? true}
                  name="is_active"
                  type="checkbox"
                />
                Product is active
              </label>
            )}
          </>
        )}

        {(mode === 'create' || mode === 'price') && (
          <>
            <label className="text-sm font-medium text-ink">
              Selling price (LKR)
              <input
                className="field-control mt-1.5 px-3 py-2.5"
                defaultValue={mode === 'price' ? product?.selling_price_lkr ?? '' : ''}
                min="0"
                name="selling_price_lkr"
                required
                step="0.01"
                type="number"
              />
            </label>
            <label className="text-sm font-medium text-ink">
              Cost price (LKR)
              <input
                className="field-control mt-1.5 px-3 py-2.5"
                defaultValue={mode === 'price' ? product?.cost_price_lkr ?? '' : ''}
                min="0"
                name="cost_price_lkr"
                required
                step="0.01"
                type="number"
              />
            </label>
            {mode === 'price' && (
              <label className="text-sm font-medium text-ink">
                Effective from
                <input
                  className="field-control mt-1.5 px-3 py-2.5"
                  defaultValue={localDate()}
                  name="valid_from"
                  required
                  type="date"
                />
              </label>
            )}
          </>
        )}

        {(error || formError) && (
          <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-alert sm:col-span-2" role="alert">
            {formError || error}
          </p>
        )}
        {mode === 'create' && categories.length === 0 && (
          <p className="text-sm text-alert sm:col-span-2">
            Create a category before adding products.
          </p>
        )}
        <div className="flex justify-end gap-2 sm:col-span-2">
          <button
            className="rounded-lg border border-line px-4 py-2.5 text-sm font-semibold text-ink hover:bg-canvas"
            onClick={onCancel}
            type="button"
          >
            Cancel
          </button>
          <button
            className="rounded-lg bg-leaf px-4 py-2.5 text-sm font-semibold text-white hover:bg-leaf-dark disabled:cursor-not-allowed disabled:opacity-60"
            disabled={busy || (mode === 'create' && categories.length === 0)}
            type="submit"
          >
            {busy ? 'Saving…' : mode === 'create' ? 'Create product' : mode === 'price' ? 'Save price' : 'Save changes'}
          </button>
        </div>
      </form>
    </section>
  )
}
