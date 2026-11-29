import {
  BrowserRouter,
  Navigate,
  Outlet,
  Route,
  Routes,
  useOutletContext,
  useSearchParams,
} from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { DashboardPage } from './features/dashboard/DashboardPage'
import { LoginPage } from './features/auth/LoginPage'
import { SectionPage } from './features/sections/SectionPage'
import {
  navigationGroups,
  roleLabels,
  type UserRole,
} from './navigation/navigation'

function isUserRole(value: string | null): value is UserRole {
  return value !== null && Object.hasOwn(roleLabels, value)
}

function DashboardLayout() {
  const [searchParams, setSearchParams] = useSearchParams()
  const roleParameter = searchParams.get('role')
  const role: UserRole = isUserRole(roleParameter) ? roleParameter : 'manager'

  function updateRole(nextRole: UserRole) {
    const nextParams = new URLSearchParams(searchParams)
    nextParams.set('preview', '1')
    nextParams.set('role', nextRole)
    setSearchParams(nextParams, { replace: true })
  }

  return (
    <AppShell role={role} onRoleChange={updateRole}>
      <Outlet context={{ role }} />
    </AppShell>
  )
}

function PreviewSection() {
  const { role } = useOutletContext<{ role: UserRole }>()
  return <SectionPage role={role} groups={navigationGroups} />
}

function PreviewDashboard() {
  const { role } = useOutletContext<{ role: UserRole }>()
  return <DashboardPage role={role} />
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

function ApplicationRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/dashboard" element={<DashboardLayout />}>
        <Route index element={<PreviewDashboard />} />
        <Route path="products" element={<PreviewSection />} />
        <Route path="categories" element={<PreviewSection />} />
        <Route path="inventory" element={<PreviewSection />} />
        <Route path="suppliers" element={<PreviewSection />} />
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
      <ApplicationRoutes />
    </BrowserRouter>
  )
}
