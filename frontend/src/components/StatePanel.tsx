import { AlertCircle, LoaderCircle, PackageOpen } from 'lucide-react'
import type { ReactNode } from 'react'

export type PanelState = 'loading' | 'error' | 'empty'

interface StatePanelProps {
  state: PanelState
  title: string
  message: string
  onRetry?: () => void
  children?: ReactNode
}

export function StatePanel({
  state,
  title,
  message,
  onRetry,
  children,
}: StatePanelProps) {
  if (state === 'loading') {
    return (
      <div
        aria-busy="true"
        aria-live="polite"
        className="flex min-h-44 flex-col items-center justify-center gap-3 rounded-xl bg-canvas/80 px-5 py-8 text-center"
        role="status"
      >
        <LoaderCircle aria-hidden="true" className="animate-spin text-leaf" size={22} />
        <span className="text-sm font-medium text-muted">{title}</span>
      </div>
    )
  }

  if (state === 'error') {
    return (
      <div
        aria-live="polite"
        className="flex min-h-44 flex-col items-center justify-center gap-3 rounded-xl bg-rose-50/70 px-5 py-8 text-center"
        role="alert"
      >
        <AlertCircle aria-hidden="true" className="text-alert" size={23} />
        <div>
          <p className="text-sm font-semibold text-ink">{title}</p>
          <p className="mt-1 max-w-sm text-sm leading-6 text-muted">{message}</p>
        </div>
        {onRetry && (
          <button
            className="rounded-lg border border-rose-200 bg-white px-3 py-2 text-sm font-semibold text-alert transition hover:bg-rose-50 focus-visible:outline-offset-2"
            onClick={onRetry}
            type="button"
          >
            Try again
          </button>
        )}
      </div>
    )
  }

  return (
    <div className="flex min-h-44 flex-col items-center justify-center gap-3 rounded-xl bg-canvas/80 px-5 py-8 text-center">
      <span className="grid size-11 place-items-center rounded-full bg-white text-leaf shadow-sm">
        <PackageOpen aria-hidden="true" size={21} />
      </span>
      <div>
        <p className="text-sm font-semibold text-ink">{title}</p>
        <p className="mt-1 max-w-sm text-sm leading-6 text-muted">{message}</p>
      </div>
      {children}
    </div>
  )
}
