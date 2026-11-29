import { useState, type FormEvent } from 'react'
import type { Supplier, SupplierDraft, SupplierUpdate } from './api'

export type SupplierFormValue =
  | { kind: 'create'; value: SupplierDraft }
  | { kind: 'update'; value: SupplierUpdate }

interface SupplierFormProps {
  supplier?: Supplier
  busy: boolean
  error?: string
  onCancel: () => void
  onSubmit: (value: SupplierFormValue) => Promise<void>
}

export function SupplierForm({
  supplier,
  busy,
  error,
  onCancel,
  onSubmit,
}: SupplierFormProps) {
  const [formError, setFormError] = useState('')

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFormError('')
    const formData = new FormData(event.currentTarget)

    try {
      if (supplier) {
        await onSubmit({
          kind: 'update',
          value: {
            supplier_name: String(formData.get('supplier_name')).trim(),
            usual_lead_time_days: Number(formData.get('usual_lead_time_days')),
            is_active: formData.get('is_active') === 'on',
          },
        })
      } else {
        await onSubmit({
          kind: 'create',
          value: {
            supplier_code: String(formData.get('supplier_code')).trim(),
            supplier_name: String(formData.get('supplier_name')).trim(),
            usual_lead_time_days: Number(formData.get('usual_lead_time_days')),
          },
        })
      }
    } catch (submitError) {
      setFormError(
        submitError instanceof Error
          ? submitError.message
          : 'Could not save supplier. Please try again.',
      )
    }
  }

  return (
    <section aria-labelledby="supplier-form-heading" className="surface-card p-5 sm:p-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="eyebrow">Supplier directory</p>
          <h2 className="mt-1 text-lg font-semibold text-ink" id="supplier-form-heading">
            {supplier ? `Edit ${supplier.supplier_code}` : 'Add a supplier'}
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
        {supplier ? (
          <label className="text-sm font-medium text-ink">
            Supplier code
            <input className="field-control mt-1.5 bg-canvas px-3 py-2.5" readOnly value={supplier.supplier_code} />
            <span className="mt-1 block text-xs font-normal text-muted">Supplier code is an immutable reference.</span>
          </label>
        ) : (
          <label className="text-sm font-medium text-ink">
            Supplier code
            <input className="field-control mt-1.5 px-3 py-2.5" maxLength={64} name="supplier_code" required />
          </label>
        )}
        <label className="text-sm font-medium text-ink">
          Supplier name
          <input
            className="field-control mt-1.5 px-3 py-2.5"
            defaultValue={supplier?.supplier_name ?? ''}
            maxLength={200}
            name="supplier_name"
            required
          />
        </label>
        <label className="text-sm font-medium text-ink">
          Usual lead time (days)
          <input
            className="field-control mt-1.5 px-3 py-2.5"
            defaultValue={supplier?.usual_lead_time_days ?? 0}
            min="0"
            max="3650"
            name="usual_lead_time_days"
            required
            step="1"
            type="number"
          />
        </label>
        {supplier && (
          <label className="flex items-center gap-2 self-end pb-3 text-sm font-medium text-ink">
            <input
              className="size-4 accent-leaf"
              defaultChecked={supplier.is_active}
              name="is_active"
              type="checkbox"
            />
            Supplier is active
          </label>
        )}
        {(error || formError) && (
          <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-alert sm:col-span-2" role="alert">
            {formError || error}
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
            disabled={busy}
            type="submit"
          >
            {busy ? 'Saving…' : supplier ? 'Save changes' : 'Create supplier'}
          </button>
        </div>
      </form>
    </section>
  )
}
