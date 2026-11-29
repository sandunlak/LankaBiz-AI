import { ArrowLeft, Construction } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { getNavigationItem, type NavigationGroup, type UserRole } from '../../navigation/navigation'

interface SectionPageProps {
  role: UserRole
  groups: NavigationGroup[]
}

export function SectionPage({ role, groups }: SectionPageProps) {
  const location = useLocation()
  const pathname = location.pathname
  const item = groups
    .flatMap((group) => group.items)
    .find((navigationItem) => navigationItem.href === pathname)

  if (!item) {
    return (
      <section className="surface-card p-7">
        <h1 className="text-xl font-semibold text-ink">Workspace page</h1>
        <p className="mt-2 text-sm text-muted">
          This preview route has no matching navigation entry.
        </p>
      </section>
    )
  }

  const canonicalItem = getNavigationItem(item.href)
  const allowed = canonicalItem?.roles.includes(role) ?? false

  if (!allowed) {
    return (
      <section aria-labelledby="access-heading" className="surface-card p-7">
        <p className="eyebrow">Role-aware preview</p>
        <h1 className="mt-2 text-xl font-semibold text-ink" id="access-heading">
          This page is not shown for this role
        </h1>
        <p className="mt-2 text-sm leading-6 text-muted">
          Navigation visibility is only a UI convenience. The backend must enforce authorization for every request.
        </p>
        <Link
          className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-leaf hover:text-leaf-dark"
          to={`/dashboard${location.search}`}
        >
          <ArrowLeft aria-hidden="true" size={16} />
          Back to dashboard
        </Link>
      </section>
    )
  }

  const Icon = item.icon
  return (
    <div className="space-y-5">
      <div>
        <p className="eyebrow">Workspace section</p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink">{item.label}</h1>
        <p className="mt-1 text-sm text-muted">{item.description}</p>
      </div>

      <section className="surface-card flex min-h-[360px] flex-col items-center justify-center px-6 py-12 text-center">
        <span className="grid size-14 place-items-center rounded-2xl bg-leaf-soft text-leaf">
          <Icon aria-hidden="true" size={25} strokeWidth={1.7} />
        </span>
        <p className="eyebrow mt-5">Foundation stage</p>
        <h2 className="mt-2 text-lg font-semibold text-ink">
          {item.label} workspace is scaffolded
        </h2>
        <p className="mt-2 max-w-md text-sm leading-6 text-muted">
          This page is a layout preview only. It will show verified information and actions after its owning service API is designed and connected.
        </p>
        <span className="mt-5 inline-flex items-center gap-2 rounded-full bg-[#f6f4eb] px-3 py-1.5 text-xs font-medium text-[#76693f]">
          <Construction aria-hidden="true" size={14} />
          Not connected to live business data
        </span>
      </section>
    </div>
  )
}
