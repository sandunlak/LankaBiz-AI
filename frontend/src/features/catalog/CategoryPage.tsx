import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { ApiError } from '../../api/client'
import { StatePanel } from '../../components/StatePanel'
import { createCategory, listCategories, updateCategory, type Category } from './api'

interface CategoryPageProps {
  accessToken: string
  canRead: boolean
  canManage: boolean
}

export function CategoryPage({ accessToken, canRead, canManage }: CategoryPageProps) {
  const [categories, setCategories] = useState<Category[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [formError, setFormError] = useState('')
  const [name, setName] = useState('')
  const [editing, setEditing] = useState<Category>()
  const [busy, setBusy] = useState(false)
  const [reloadKey, setReloadKey] = useState(0)

  useEffect(() => {
    if (!canRead) return
    const controller = new AbortController()
    listCategories(accessToken, controller.signal)
      .then(setCategories)
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) {
          setError(loadError instanceof Error ? loadError.message : 'Categories could not be loaded.')
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false)
      })
    return () => controller.abort()
  }, [accessToken, canRead, reloadKey])

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setFormError('')
    try {
      if (editing) {
        await updateCategory(accessToken, editing.category_id, name)
      } else {
        await createCategory(accessToken, name)
      }
      setName('')
      setEditing(undefined)
      setReloadKey((current) => current + 1)
    } catch (submitError) {
      setFormError(
        submitError instanceof ApiError && submitError.status === 409
          ? 'That category name already exists.'
          : submitError instanceof Error
            ? submitError.message
            : 'Could not save the category.',
      )
    } finally {
      setBusy(false)
    }
  }

  if (!canRead) {
    return <StatePanel message="Ask an owner or manager to grant catalogue read access." state="error" title="Category access is restricted" />
  }

  return (
    <div className="space-y-5">
      <header className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div>
          <p className="eyebrow">Catalog service</p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">Categories</h1>
          <p className="mt-1 text-sm text-muted">Keep product categories consistent across the catalogue.</p>
        </div>
        <Link className="text-sm font-semibold text-leaf hover:text-leaf-dark" to="/dashboard/products">
          Back to products
        </Link>
      </header>

      {canManage && (
        <form className="surface-card grid gap-3 p-4 sm:grid-cols-[1fr_auto]" onSubmit={submit}>
          <label className="text-sm font-medium text-ink" htmlFor="category-name">
            {editing ? `Rename ${editing.name}` : 'New category'}
            <input
              className="field-control mt-1.5 px-3 py-2.5"
              id="category-name"
              maxLength={120}
              onChange={(event) => setName(event.target.value)}
              required
              value={name}
            />
          </label>
          <div className="flex items-end gap-2">
            {editing && (
              <button
                className="rounded-lg border border-line px-3 py-2.5 text-sm font-semibold text-ink"
                onClick={() => {
                  setEditing(undefined)
                  setName('')
                  setFormError('')
                }}
                type="button"
              >
                Cancel
              </button>
            )}
            <button
              className="rounded-lg bg-leaf px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
              disabled={busy}
              type="submit"
            >
              {busy ? 'Saving…' : editing ? 'Save name' : 'Add category'}
            </button>
          </div>
          {formError && <p className="text-sm text-alert sm:col-span-2" role="alert">{formError}</p>}
        </form>
      )}

      {loading ? (
        <StatePanel message="Loading categories." state="loading" title="Loading categories" />
      ) : error ? (
        <StatePanel
          message={error}
          onRetry={() => {
            setLoading(true)
            setError('')
            setReloadKey((current) => current + 1)
          }}
          state="error"
          title="Could not load categories"
        />
      ) : categories.length === 0 ? (
        <StatePanel message="Add the first category above, then products can be assigned to it." state="empty" title="No categories yet" />
      ) : (
        <section aria-label="Categories" className="surface-card divide-y divide-line">
          {categories.map((category) => (
            <div className="flex items-center justify-between gap-3 px-4 py-4 sm:px-5" key={category.category_id}>
              <div>
                <p className="font-semibold text-ink">{category.name}</p>
              </div>
              {canManage && (
                <button
                  className="rounded-lg border border-line px-3 py-2 text-xs font-semibold text-ink hover:bg-canvas"
                  onClick={() => {
                    setEditing(category)
                    setName(category.name)
                    setFormError('')
                  }}
                  type="button"
                >
                  Rename
                </button>
              )}
            </div>
          ))}
        </section>
      )}
    </div>
  )
}
