import {
  ArrowUpRight,
  Boxes,
  CalendarDays,
  CircleHelp,
  ClipboardList,
  Package,
  ShoppingBasket,
  Sparkles,
  TrendingUp,
} from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { StatePanel } from '../../components/StatePanel'
import type { UserRole } from '../../navigation/navigation'

const metrics = [
  { label: 'Sales today', icon: TrendingUp },
  { label: 'Transactions', icon: ClipboardList },
  { label: 'Average basket', icon: ShoppingBasket },
  { label: 'Low stock items', icon: Boxes },
]

const quickLinks = [
  {
    title: 'Manage products',
    description: 'Keep your catalogue up to date',
    href: '/dashboard/products',
    icon: Package,
    tone: 'bg-[#eaf4ed] text-leaf',
    roles: ['owner', 'manager', 'inventory_manager'],
  },
  {
    title: 'Receive a purchase',
    description: 'Record stock received from suppliers',
    href: '/dashboard/purchases',
    icon: ShoppingBasket,
    tone: 'bg-[#f5f0e5] text-[#927238]',
    roles: ['owner', 'manager', 'inventory_manager'],
  },
  {
    title: 'Open point of sale',
    description: 'Start a checkout when POS is connected',
    href: '/dashboard/pos',
    icon: TrendingUp,
    tone: 'bg-[#edf1f8] text-[#586f9c]',
    roles: ['owner', 'manager', 'cashier'],
  },
]

interface DashboardPageProps {
  role: UserRole
}

export function DashboardPage({ role }: DashboardPageProps) {
  const location = useLocation()
  const visibleQuickLinks = quickLinks.filter((link) => link.roles.includes(role))

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="eyebrow">Store overview</p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-ink sm:text-[1.8rem]">
            Good morning
          </h1>
          <p className="mt-1 text-sm text-muted">
            A clear view of your store starts here.
          </p>
        </div>
        <span className="inline-flex w-fit items-center gap-2 rounded-lg border border-line bg-white px-3 py-2 text-xs font-medium text-muted">
          <CalendarDays aria-hidden="true" size={15} />
          Today
        </span>
      </div>

      <section aria-label="Business metrics not yet connected" className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map(({ label, icon: Icon }) => (
          <article className="surface-card p-4 sm:p-5" key={label}>
            <div className="flex items-center justify-between">
              <p className="text-sm font-medium text-muted">{label}</p>
              <span className="grid size-9 place-items-center rounded-xl bg-[#f2f6f1] text-leaf">
                <Icon aria-hidden="true" size={18} strokeWidth={1.8} />
              </span>
            </div>
            <p aria-label={`${label} unavailable`} className="mt-4 text-3xl font-semibold tracking-tight text-ink">
              —
            </p>
            <p className="mt-1 text-xs text-muted">Waiting for a connected business API</p>
          </article>
        ))}
      </section>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.55fr)_minmax(300px,0.9fr)]">
        <section aria-labelledby="sales-trend-heading" className="surface-card p-5 sm:p-6">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-ink" id="sales-trend-heading">
                Sales overview
              </h2>
              <p className="mt-1 text-xs text-muted">
                Trends will appear when Analytics is connected.
              </p>
            </div>
            <span className="rounded-lg border border-line px-2.5 py-1.5 text-xs font-medium text-muted">
              Last 7 days
            </span>
          </div>
          <div className="mt-5">
            <StatePanel
              message="No sales data is connected yet. This space will show verified sales trends when the Analytics API is available."
              state="empty"
              title="Your sales overview will appear here"
            />
          </div>
        </section>

        <section aria-labelledby="inventory-heading" className="surface-card p-5 sm:p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <h2 className="text-base font-semibold text-ink" id="inventory-heading">
                Inventory health
              </h2>
              <p className="mt-1 text-xs text-muted">
                Stock alerts from your inventory service
              </p>
            </div>
            <span className="grid size-9 place-items-center rounded-xl bg-[#f2f6f1] text-leaf">
              <Boxes aria-hidden="true" size={18} />
            </span>
          </div>
          <div className="mt-5">
            <StatePanel
              message="Connect Retail Operations to see current stock and reorder alerts."
              state="empty"
              title="No inventory feed connected"
            />
          </div>
        </section>
      </div>

      <section aria-labelledby="quick-actions-heading">
        <div className="mb-3 flex items-end justify-between gap-3">
          <div>
            <p className="eyebrow">Get started</p>
            <h2 className="mt-1 text-base font-semibold text-ink" id="quick-actions-heading">
              Your store, at your fingertips
            </h2>
          </div>
          <span className="hidden text-xs text-muted sm:inline">
            Shortcuts open preview pages
          </span>
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {visibleQuickLinks.map(({ title, description, href, icon: Icon, tone }) => (
            <Link
              className="surface-card group flex items-center gap-4 p-4 transition hover:-translate-y-0.5 hover:border-[#cbded0] hover:shadow-md focus-visible:outline-offset-2"
              key={href}
              to={`${href}${location.search}`}
            >
              <span className={`grid size-11 shrink-0 place-items-center rounded-xl ${tone}`}>
                <Icon aria-hidden="true" size={19} />
              </span>
              <span className="min-w-0 flex-1">
                <span className="block text-sm font-semibold text-ink">{title}</span>
                <span className="mt-1 block text-xs leading-5 text-muted">{description}</span>
              </span>
              <ArrowUpRight
                aria-hidden="true"
                className="shrink-0 text-muted transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-leaf"
                size={17}
              />
            </Link>
          ))}
        </div>
      </section>

      {role !== 'cashier' && (
        <section className="surface-card flex flex-col gap-4 overflow-hidden bg-[#fbfcfa] p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
          <div className="flex items-start gap-3">
            <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-[#edf6e9] text-leaf">
              <Sparkles aria-hidden="true" size={19} />
            </span>
            <div>
              <h2 className="text-sm font-semibold text-ink">A helpful assistant, when you need it</h2>
              <p className="mt-1 max-w-2xl text-xs leading-5 text-muted">
                The AI assistant will answer from approved business data after its service and access controls are connected.
              </p>
            </div>
          </div>
          <Link
            className="inline-flex w-fit items-center gap-2 rounded-lg border border-line bg-white px-3 py-2 text-xs font-semibold text-ink transition hover:border-[#cbded0] hover:text-leaf"
            to={`/dashboard/assistant${location.search}`}
          >
            <CircleHelp aria-hidden="true" size={15} />
            Explore assistant preview
          </Link>
        </section>
      )}
    </div>
  )
}
