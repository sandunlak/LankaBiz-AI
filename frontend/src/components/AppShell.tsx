import { useState, type ReactNode } from 'react'
import {
  Bell,
  ChevronDown,
  Menu,
  ShieldCheck,
  X,
} from 'lucide-react'
import { NavLink, useLocation } from 'react-router-dom'
import {
  getNavigationForRole,
  getNavigationForRoles,
  roleLabels,
  type UserRole,
} from '../navigation/navigation'
import { Brand } from './Brand'

interface AppShellProps {
  role: UserRole
  onRoleChange: (role: UserRole) => void
  children: ReactNode
  authenticated?: boolean
  userRoles?: UserRole[]
  displayName?: string
  onSignOut?: () => void
}

const roles = Object.entries(roleLabels) as [UserRole, string][]

export function AppShell({
  role,
  onRoleChange,
  children,
  authenticated = false,
  userRoles = [role],
  displayName = 'Preview account',
  onSignOut,
}: AppShellProps) {
  const [mobileNavigationOpen, setMobileNavigationOpen] = useState(false)
  const location = useLocation()
  const groups = authenticated
    ? getNavigationForRoles(userRoles)
    : getNavigationForRole(role)

  return (
    <div className="min-h-screen bg-canvas lg:flex">
      {mobileNavigationOpen && (
        <button
          aria-label="Close navigation"
          className="fixed inset-0 z-30 bg-ink/35 lg:hidden"
          onClick={() => setMobileNavigationOpen(false)}
          type="button"
        />
      )}

      <aside
        aria-label="Primary navigation"
        className={`fixed inset-y-0 left-0 z-40 flex w-[264px] flex-col border-r border-line bg-white transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:translate-x-0 ${
          mobileNavigationOpen
            ? 'visible translate-x-0'
            : '-translate-x-full max-lg:invisible lg:visible'
        }`}
        id="primary-navigation"
      >
        <div className="flex h-[78px] items-center justify-between border-b border-line px-6">
          <Brand />
          <button
            aria-label="Close menu"
            className="grid size-9 place-items-center rounded-lg text-muted hover:bg-canvas lg:hidden"
            onClick={() => setMobileNavigationOpen(false)}
            type="button"
          >
            <X aria-hidden="true" size={19} />
          </button>
        </div>

        <nav aria-label="Main navigation" className="flex-1 overflow-y-auto px-3 py-5">
          {groups.map((group) => (
            <div className="mb-6" key={group.label}>
              <p className="mb-2 px-3 text-[0.64rem] font-bold tracking-[0.14em] text-muted/80 uppercase">
                {group.label}
              </p>
              <ul className="space-y-1">
                {group.items.map((item) => {
                  const Icon = item.icon
                  const to = `${item.href}${location.search}`
                  return (
                    <li key={item.href}>
                      <NavLink
                        aria-label={item.description}
                        className={({ isActive }) =>
                          `group flex min-h-10 items-center gap-3 rounded-lg px-3 py-2 text-[0.84rem] font-medium transition ${
                            isActive
                              ? 'bg-leaf-soft text-leaf-dark'
                              : 'text-[#5d6b61] hover:bg-canvas hover:text-ink'
                          }`
                        }
                        end={item.href === '/dashboard'}
                        onClick={() => setMobileNavigationOpen(false)}
                        to={to}
                      >
                        <Icon aria-hidden="true" className="shrink-0" size={17} strokeWidth={1.8} />
                        <span className="flex-1">{item.label}</span>
                        {item.href === '/dashboard' &&
                          location.pathname === item.href && (
                            <span
                              aria-hidden="true"
                              className="size-1.5 rounded-full bg-leaf"
                            />
                          )}
                      </NavLink>
                    </li>
                  )
                })}
              </ul>
            </div>
          ))}
        </nav>

        {!authenticated && <label className="mx-3 mb-3 block sm:hidden">
          <span className="mb-1.5 block text-xs font-medium text-muted">
            Preview navigation as
          </span>
          <select
            aria-label="Preview navigation as a role"
            className="field-control px-3 py-2.5 text-sm font-medium"
            onChange={(event) => onRoleChange(event.target.value as UserRole)}
            value={role}
          >
            {roles.map(([roleValue, label]) => (
              <option key={roleValue} value={roleValue}>
                {label}
              </option>
            ))}
          </select>
        </label>}

        <div className="m-3 rounded-xl bg-[#f3f7f2] p-3.5">
          <div className="flex items-center gap-2 text-[0.73rem] font-semibold text-[#486452]">
            <ShieldCheck aria-hidden="true" size={16} />
            <span>Role-aware workspace</span>
          </div>
          <p className="mt-1.5 text-xs leading-5 text-muted">
            {authenticated
              ? 'API permissions are enforced for every request.'
              : 'Preview navigation only. The API will enforce permissions.'}
          </p>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-20 flex h-[78px] items-center justify-between border-b border-line bg-white/95 px-4 backdrop-blur sm:px-7 lg:px-9">
          <div className="flex items-center gap-3">
            <button
              aria-controls="primary-navigation"
              aria-expanded={mobileNavigationOpen}
              aria-label={mobileNavigationOpen ? 'Close menu' : 'Open menu'}
              className="grid size-10 place-items-center rounded-xl border border-line text-ink lg:hidden"
              onClick={() => setMobileNavigationOpen((open) => !open)}
              type="button"
            >
              <Menu aria-hidden="true" size={19} />
            </button>
            <div className="hidden sm:block">
              <p className="text-sm font-semibold text-ink">Store workspace</p>
              <p className="mt-0.5 text-xs text-muted">
                {authenticated ? 'Authenticated workspace' : 'Prototype preview'}
              </p>
            </div>
            {!authenticated && (
              <span className="rounded-full border border-[#dceade] bg-[#f1f8f2] px-2.5 py-1 text-[0.68rem] font-semibold text-leaf-dark sm:hidden">
                Preview
              </span>
            )}
          </div>

          <div className="flex items-center gap-2.5 sm:gap-4">
            {!authenticated && <label className="hidden items-center gap-2 sm:flex">
              <span className="text-xs font-medium text-muted">Preview as</span>
              <span className="relative">
                <select
                  aria-label="Preview navigation as a role"
                  className="field-control min-w-40 appearance-none py-2 pr-9 pl-3 text-sm font-medium"
                  onChange={(event) => onRoleChange(event.target.value as UserRole)}
                  value={role}
                >
                  {roles.map(([roleValue, label]) => (
                    <option key={roleValue} value={roleValue}>
                      {label}
                    </option>
                  ))}
                </select>
                <ChevronDown
                  aria-hidden="true"
                  className="pointer-events-none absolute top-1/2 right-3 -translate-y-1/2 text-muted"
                  size={15}
                />
              </span>
            </label>}
            <span aria-hidden="true" className="hidden h-8 w-px bg-line sm:block" />
            <button
              aria-label="Notifications are not connected"
              className="grid size-10 place-items-center rounded-xl border border-line text-muted"
              disabled
              title="Notifications are not connected yet"
              type="button"
            >
              <Bell aria-hidden="true" size={18} />
            </button>
            <div className="flex items-center gap-2.5">
              <span className="grid size-9 place-items-center rounded-full bg-[#e6f2e7] text-xs font-bold text-leaf-dark">
                P
              </span>
              <span className="hidden leading-tight md:block">
                <span className="block text-xs font-semibold text-ink">{displayName}</span>
                <span className="mt-1 block text-[0.68rem] text-muted">
                  {authenticated ? userRoles.map((item) => roleLabels[item]).join(', ') : roleLabels[role]}
                </span>
              </span>
            </div>
            {authenticated && onSignOut && (
              <button
                className="rounded-lg border border-line px-3 py-2 text-xs font-semibold text-ink hover:bg-canvas"
                onClick={onSignOut}
                type="button"
              >
                Sign out
              </button>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1480px] px-4 py-6 sm:px-7 sm:py-8 lg:px-9">
          {!authenticated && <div className="mb-5 flex items-center justify-between gap-3 rounded-xl border border-[#dceade] bg-[#f0f7f0] px-4 py-3">
            <p className="text-xs leading-5 text-[#44634f] sm:text-sm">
              <strong className="font-semibold">Prototype preview.</strong>{' '}
              Not signed in; business data and actions are not connected.
            </p>
            <span className="hidden shrink-0 rounded-full bg-white px-2.5 py-1 text-[0.67rem] font-semibold text-[#567560] sm:inline-flex">
              {roleLabels[role]} view
            </span>
          </div>}
          {children}
        </main>
      </div>
    </div>
  )
}
