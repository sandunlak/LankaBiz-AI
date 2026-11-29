import {
  BrowserRouter,
  Navigate,
  Outlet,
  Route,
  Routes,
  useLocation,
  useOutletContext,
  useSearchParams,
} from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { StatePanel } from './components/StatePanel'
import { AuthProvider } from './auth/AuthProvider'
import { useAuth } from './auth/useAuth'
import type { CurrentUser } from './auth/types'
import { LoginPage } from './features/auth/LoginPage'
import { CategoryPage } from './features/catalog/CategoryPage'
import { ProductPage } from './features/catalog/ProductPage'
import { DashboardPage } from './features/dashboard/DashboardPage'
import { SectionPage } from './features/sections/SectionPage'
import { SupplierPage } from './features/suppliers/SupplierPage'
import {
  navigationGroups,
  roleLabels,
  type UserRole,
} from './navigation/navigation'

interface DashboardContext {
  role: UserRole
  preview: boolean
  accessToken?: string
  user?: CurrentUser
}

function isUserRole(value: string | null): value is UserRole {
  return value !== null && Object.hasOwn(roleLabels, value)
}

function DashboardLayout() {
  const [searchParams, setSearchParams] = useSearchParams()
  const location = useLocation()
  const auth = useAuth()
  const roleParameter = searchParams.get('role')
  const preview = searchParams.get('preview') === '1'
  const previewRole: UserRole = isUserRole(roleParameter) ? roleParameter : 'manager'

  function updateRole(nextRole: UserRole) {
    const nextParams = new URLSearchParams(searchParams)
    nextParams.set('preview', '1')
    nextParams.set('role', nextRole)
    setSearchParams(nextParams, { replace: true })
  }

  if (preview) {
    return (
      <AppShell role={previewRole} onRoleChange={updateRole}>
        <Outlet context={{ role: previewRole, preview: true } satisfies DashboardContext} />
      </AppShell>
    )
  }

  if (auth.status === 'loading') {
    return (
      <main className="mx-auto max-w-2xl p-6">
        <StatePanel message="Checking your sign-in." state="loading" title="Loading workspace" />
      </main>
    )
  }

  if (auth.status === 'error') {
    return (
      <main className="mx-auto max-w-2xl p-6">
        <StatePanel
          message={auth.error ?? 'Sign-in failed.'}
          state="error"
          title="Could not open your workspace"
        />
      </main>
    )
  }

  if (auth.status !== 'authenticated' || !auth.accessToken || !auth.user) {
    return <Navigate to="/login" replace state={{ returnTo: location.pathname }} />
  }

  const role = auth.user.roles[0] ?? 'manager'
  return (
    <AppShell
      authenticated
      displayName={auth.user.display_name}
      onRoleChange={() => undefined}
      onSignOut={auth.signOut}
      role={role}
      userRoles={auth.user.roles}
    >
      <Outlet
        context={{
          role,
          preview: false,
          accessToken: auth.accessToken,
          user: auth.user,
        } satisfies DashboardContext}
      />
    </AppShell>
  )
}

function PreviewSection() {
  const { role } = useOutletContext<DashboardContext>()
  return <SectionPage role={role} groups={navigationGroups} />
}

function PreviewDashboard() {
  const { role } = useOutletContext<DashboardContext>()
  return <DashboardPage role={role} />
}

function ProductRoute() {
  const context = useOutletContext<DashboardContext>()
  if (context.preview) return <PreviewSection />
  if (!context.accessToken || !context.user) return null
  return (
    <ProductPage
      accessToken={context.accessToken}
      canManage={context.user.permissions.includes('catalog:manage')}
      canRead={context.user.permissions.includes('catalog:read')}
    />
  )
}

function CategoryRoute() {
  const context = useOutletContext<DashboardContext>()
  if (context.preview) return <PreviewSection />
  if (!context.accessToken || !context.user) return null
  return (
    <CategoryPage
      accessToken={context.accessToken}
      canManage={context.user.permissions.includes('catalog:manage')}
      canRead={context.user.permissions.includes('catalog:read')}
    />
  )
}

function SupplierRoute() {
  const context = useOutletContext<DashboardContext>()
  if (context.preview) return <PreviewSection />
  if (!context.accessToken || !context.user) return null
  return (
    <SupplierPage
      accessToken={context.accessToken}
      canManage={context.user.permissions.includes('suppliers:manage')}
      canRead={context.user.permissions.includes('suppliers:read')}
      canReadPurchases={context.user.permissions.includes('purchases:read')}
    />
  )
}

function PreviewNotFound() {
  return (
    <section className="surface-card p-8">
      <p className="eyebrow">Workspace preview</p>
      <h1 className="mt-2 text-2xl font-semibold text-ink">Page not found</h1>
      <p className="mt-2 text-sm text-muted">
        This preview route is not part of the current application shell.
      </p>
    </section>
  )
}

function AuthCallbackPage() {
  const { status, error } = useAuth()
  if (status === 'error') {
    return (
      <main className="mx-auto max-w-2xl p-6">
        <StatePanel message={error ?? 'Sign-in failed.'} state="error" title="Sign-in could not be completed" />
        <p className="mt-4 text-center text-sm">
          <a className="font-semibold text-leaf hover:text-leaf-dark" href="/login">Return to sign in</a>
        </p>
      </main>
    )
  }
  return (
    <main className="mx-auto max-w-2xl p-6">
      <StatePanel message="Verifying your team account with the API." state="loading" title="Completing sign-in" />
    </main>
  )
}

function ApplicationRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/auth/callback" element={<AuthCallbackPage />} />
      <Route path="/dashboard" element={<DashboardLayout />}>
        <Route index element={<PreviewDashboard />} />
        <Route path="products" element={<ProductRoute />} />
        <Route path="categories" element={<CategoryRoute />} />
        <Route path="suppliers" element={<SupplierRoute />} />
        <Route path="inventory" element={<PreviewSection />} />
        <Route path="purchases" element={<PreviewSection />} />
        <Route path="pos" element={<PreviewSection />} />
        <Route path="sales-history" element={<PreviewSection />} />
        <Route path="returns" element={<PreviewSection />} />
        <Route path="wastage" element={<PreviewSection />} />
        <Route path="reports" element={<PreviewSection />} />
        <Route path="assistant" element={<PreviewSection />} />
        <Route path="users" element={<PreviewSection />} />
        <Route path="settings" element={<PreviewSection />} />
        <Route path="*" element={<PreviewNotFound />} />
      </Route>
      <Route path="/" element={<Navigate to="/login" replace />} />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ApplicationRoutes />
      </AuthProvider>
    </BrowserRouter>
  )
}
