# LankaBiz AI frontend

The React + TypeScript + Vite + Tailwind CSS application includes the
responsive shell, an authenticated Cognito PKCE sign-in flow, a separate
non-operational preview, Product/Category Management, and Supplier Management.
Other workspaces remain previews.

## Run locally

```powershell
npm install
Copy-Item .env.example .env
npm run dev
```

Set `VITE_API_BASE_URL` to the API Gateway's `/api/v1` base. Configure
`VITE_COGNITO_AUTHORITY` with the Cognito hosted-UI domain and
`VITE_COGNITO_CLIENT_ID` with a public SPA app-client ID. Register the
callback URI `/auth/callback` and logout URI `/login` with that client; the
app client must use Authorization Code + PKCE and must not have a client
secret. These values are deployment configuration, not credentials.

The browser stores only the temporary OAuth state and PKCE verifier in
`sessionStorage`; the access token stays in memory and is cleared on expiry
or sign-out. After code exchange it calls the gateway's authenticated
`GET /api/v1/me`, which must return the subject, display name, roles and
effective permissions. The gateway must validate Cognito and forward the
separate signed permission context expected by Catalog and Retail Operations.
The Cognito user pool, Authorization Service, API Gateway, `/me` endpoint,
and deployment configuration are not provisioned in this repository. Until
they are configured, production sign-in and live browser API calls cannot
complete.

Use **Preview the dashboard** to inspect the UI without signing in. Preview
role selection is presentation-only and cannot access business APIs.

## Product and supplier pages

- Products/categories use Catalog APIs for search, category assignment,
  active/deactivated state, reorder level, current prices, and price history.
  Price changes are submitted as new effective-dated records.
- Suppliers use Retail Operations APIs for create/update/search. Supplier
  product links are derived from received purchase history; no preferred
  vendor association or unsupported contact fields are fabricated.
- Product and supplier writes are rendered only for the matching permission,
  while the service independently authorizes every request.
- Loading, empty, validation, conflict, permission and network failures have
  visible UI states. Money remains string-valued in the browser.
- No processed records are automatically seeded. The source documentation
  identifies the current supplier names and prices as fictional synthetic
  demo data, not records for the user's shop.

Useful checks:

```powershell
npm test
npm run build
npm run lint
```

## Main components

- `src/App.tsx` defines preview/authenticated routes and protects business
  pages.
- `src/auth/cognito.ts` implements Cognito Authorization Code + PKCE and
  keeps access tokens in memory.
- `src/auth/AuthProvider.tsx` exchanges the callback and loads the gateway's
  current-user profile.
- `src/components/AppShell.tsx` provides responsive navigation and distinct
  preview/authenticated states.
- `src/features/catalog/` contains typed Catalog requests and product,
  category, and price-history screens/forms.
- `src/features/suppliers/` contains typed supplier and purchase-history
  requests and screens/forms.
- `src/api/client.ts` is the fetch boundary; it omits cookies, attaches
  bearer tokens explicitly, and surfaces typed HTTP errors.
- `src/components/StatePanel.tsx` renders accessible loading, error and
  empty states.
