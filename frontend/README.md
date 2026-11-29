# LankaBiz AI frontend

The initial React + TypeScript + Vite + Tailwind CSS frontend includes the
login layout, a responsive role-aware application shell, a data-empty
dashboard structure, navigation placeholders, and a typed API client.
Authentication and business APIs are intentionally not connected yet.

## Run locally

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

The default API base is `/api/v1`. Override `VITE_API_BASE_URL` in the
ignored `.env` file when using a separate API gateway. The current backend
foundation does not yet expose business or authentication endpoints.

Useful checks:

```powershell
npm test
npm run build
npm run lint
```

Open `/login`, then choose **Preview the dashboard** to inspect the shell.
The role selector changes preview navigation only. It does not sign a user in
or grant permissions. Dashboard figures remain unavailable until real APIs
return approved data.

## Main components

- `src/App.tsx` defines login, dashboard, and section-preview routes.
- `src/components/AppShell.tsx` provides responsive sidebar navigation,
  header, and role-preview control.
- `src/navigation/navigation.ts` contains role-filtered navigation entries.
  It is presentation logic only; API authorization remains authoritative.
- `src/features/auth/LoginPage.tsx` renders the accessible login form,
  validates fields, and clearly reports that Cognito sign-in is not wired.
  Credentials are not sent or persisted.
- `src/features/dashboard/DashboardPage.tsx` composes metric cards and
  report panels with explicit no-data states; it never invents metrics.
- `src/components/StatePanel.tsx` is a reusable loading/error/empty state
  component with accessible announcements and optional retry.
- `src/api/client.ts` is the integration boundary. Callers pass any
  short-lived access token in memory; the client omits cookies, uses
  `/api/v1` by default, and throws typed `ApiError` values.
- `src/**/*.test.*` verifies validation, role filtering, empty/loading/error
  UI, API client behavior, and safe error handling.

Component props define inputs such as a user's preview role or a panel's
loading state. React state is local and temporary (for example form input
and mobile menu visibility). When API contracts are finalized, feature
components should request data through `apiRequest`/`apiGet`, render the
loading/error/empty states, and use the server's permissions—not hidden
navigation—to authorize actions.
