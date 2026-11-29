export interface CognitoCallbackResult {
  accessToken: string
  returnTo: string
  expiresAt: number
}

interface CognitoConfiguration {
  authority: string
  clientId: string
  redirectUri: string
  logoutUri: string
}

interface CognitoTokenResponse {
  access_token?: unknown
  token_type?: unknown
  expires_in?: unknown
}

const STATE_KEY = 'lankabiz.oidc.state'
const VERIFIER_KEY = 'lankabiz.oidc.verifier'
const RETURN_TO_KEY = 'lankabiz.oidc.return_to'
let accessToken: string | undefined
let accessTokenExpiresAt = 0
let callbackPromise: Promise<CognitoCallbackResult> | undefined

function getConfiguration(): CognitoConfiguration | undefined {
  const authority = import.meta.env.VITE_COGNITO_AUTHORITY?.replace(/\/+$/, '')
  const clientId = import.meta.env.VITE_COGNITO_CLIENT_ID
  if (!authority || !clientId) return undefined

  const authorityUrl = new URL(authority)
  if (authorityUrl.protocol !== 'https:') {
    throw new Error('Cognito authority must use HTTPS.')
  }

  const origin = window.location.origin
  return {
    authority,
    clientId,
    redirectUri:
      import.meta.env.VITE_COGNITO_REDIRECT_URI || `${origin}/auth/callback`,
    logoutUri: import.meta.env.VITE_COGNITO_LOGOUT_URI || `${origin}/login`,
  }
}

function randomUrlSafeValue(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(32))
  let binary = ''
  for (const byte of bytes) binary += String.fromCharCode(byte)
  return btoa(binary).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '')
}

async function createChallenge(verifier: string): Promise<string> {
  const bytes = new TextEncoder().encode(verifier)
  const digest = await crypto.subtle.digest('SHA-256', bytes)
  let binary = ''
  for (const byte of new Uint8Array(digest)) binary += String.fromCharCode(byte)
  return btoa(binary).replaceAll('+', '-').replaceAll('/', '_').replace(/=+$/, '')
}

function safeReturnPath(value: string): string {
  return value.startsWith('/') && !value.startsWith('//') ? value : '/dashboard'
}

export function isCognitoConfigured(): boolean {
  return Boolean(
    import.meta.env.VITE_COGNITO_AUTHORITY &&
      import.meta.env.VITE_COGNITO_CLIENT_ID,
  )
}

export async function beginCognitoSignIn(returnTo = '/dashboard'): Promise<void> {
  const config = getConfiguration()
  if (!config) {
    throw new Error('Cognito sign-in is not configured for this environment.')
  }

  const state = randomUrlSafeValue()
  const verifier = randomUrlSafeValue()
  const challenge = await createChallenge(verifier)
  window.sessionStorage.setItem(STATE_KEY, state)
  window.sessionStorage.setItem(VERIFIER_KEY, verifier)
  window.sessionStorage.setItem(RETURN_TO_KEY, safeReturnPath(returnTo))

  const authorizeUrl = new URL('/oauth2/authorize', config.authority)
  authorizeUrl.search = new URLSearchParams({
    client_id: config.clientId,
    response_type: 'code',
    scope: 'openid email profile',
    redirect_uri: config.redirectUri,
    state,
    code_challenge_method: 'S256',
    code_challenge: challenge,
  }).toString()
  window.location.assign(authorizeUrl.toString())
}

async function exchangeCallbackCode(
  callbackUrl: string,
): Promise<CognitoCallbackResult> {
  const config = getConfiguration()
  if (!config) {
    throw new Error('Cognito sign-in is not configured for this environment.')
  }

  const callback = new URL(callbackUrl)
  const error = callback.searchParams.get('error')
  if (error) {
    window.sessionStorage.removeItem(STATE_KEY)
    window.sessionStorage.removeItem(VERIFIER_KEY)
    window.sessionStorage.removeItem(RETURN_TO_KEY)
    throw new Error('Identity provider sign-in was not completed.')
  }

  const code = callback.searchParams.get('code')
  const receivedState = callback.searchParams.get('state')
  const expectedState = window.sessionStorage.getItem(STATE_KEY)
  const verifier = window.sessionStorage.getItem(VERIFIER_KEY)
  const returnTo = safeReturnPath(
    window.sessionStorage.getItem(RETURN_TO_KEY) || '/dashboard',
  )
  window.sessionStorage.removeItem(STATE_KEY)
  window.sessionStorage.removeItem(VERIFIER_KEY)
  window.sessionStorage.removeItem(RETURN_TO_KEY)

  if (!code || !receivedState || !expectedState || receivedState !== expectedState || !verifier) {
    throw new Error('Sign-in response could not be verified. Please try again.')
  }

  const response = await fetch(`${config.authority}/oauth2/token`, {
    method: 'POST',
    credentials: 'omit',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams({
      grant_type: 'authorization_code',
      client_id: config.clientId,
      code,
      redirect_uri: config.redirectUri,
      code_verifier: verifier,
    }),
  })

  if (!response.ok) {
    throw new Error('Sign-in could not be completed. Please try again.')
  }

  const tokens = (await response.json()) as CognitoTokenResponse
  if (
    typeof tokens.access_token !== 'string' ||
    tokens.token_type !== 'Bearer' ||
    typeof tokens.expires_in !== 'number' ||
    !Number.isFinite(tokens.expires_in) ||
    tokens.expires_in <= 0
  ) {
    throw new Error('Identity provider returned an invalid sign-in response.')
  }

  accessToken = tokens.access_token
  accessTokenExpiresAt = Date.now() + tokens.expires_in * 1000
  return {
    accessToken,
    returnTo,
    expiresAt: accessTokenExpiresAt,
  }
}

export function completeCognitoSignIn(
  callbackUrl = window.location.href,
): Promise<CognitoCallbackResult> {
  if (!callbackPromise) {
    callbackPromise = exchangeCallbackCode(callbackUrl)
  }
  return callbackPromise
}

export function getCognitoAccessToken(): string | undefined {
  if (Date.now() >= accessTokenExpiresAt) {
    clearCognitoSession()
    return undefined
  }
  return accessToken
}

export function clearCognitoSession(): void {
  accessToken = undefined
  accessTokenExpiresAt = 0
  callbackPromise = undefined
}

export function redirectToCognitoLogout(): void {
  const config = getConfiguration()
  clearCognitoSession()
  if (!config) return

  const logoutUrl = new URL('/logout', config.authority)
  logoutUrl.search = new URLSearchParams({
    client_id: config.clientId,
    logout_uri: config.logoutUri,
  }).toString()
  window.location.assign(logoutUrl.toString())
}
