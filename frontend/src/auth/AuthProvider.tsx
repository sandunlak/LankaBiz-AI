import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { apiGet } from '../api/client'
import {
  beginCognitoSignIn,
  clearCognitoSession,
  completeCognitoSignIn,
  redirectToCognitoLogout,
} from './cognito'
import { roleLabels, type UserRole } from '../navigation/navigation'
import { AuthContext } from './context'
import type { AuthenticationStatus, CurrentUser } from './types'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function isCurrentUser(value: unknown): value is CurrentUser {
  if (!isRecord(value)) return false
  const record = value
  const validRoles = new Set(Object.keys(roleLabels))
  return (
    typeof record.sub === 'string' &&
    record.sub.length > 0 &&
    typeof record.display_name === 'string' &&
    record.display_name.length > 0 &&
    Array.isArray(record.roles) &&
    record.roles.length > 0 &&
    record.roles.every(
      (role): role is UserRole =>
        typeof role === 'string' && validRoles.has(role),
    ) &&
    Array.isArray(record.permissions) &&
    record.permissions.every(
      (permission) => typeof permission === 'string' && permission.length > 0,
    ) &&
    (record.email === undefined || typeof record.email === 'string')
  )
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const location = useLocation()
  const navigate = useNavigate()
  const [status, setStatus] = useState<AuthenticationStatus>(
    location.pathname === '/auth/callback' ? 'loading' : 'unauthenticated',
  )
  const [accessToken, setAccessToken] = useState<string>()
  const [expiresAt, setExpiresAt] = useState<number>()
  const [user, setUser] = useState<CurrentUser>()
  const [error, setError] = useState<string>()

  useEffect(() => {
    if (location.pathname !== '/auth/callback') return
    let active = true

    void completeCognitoSignIn()
      .then(async (result) => {
        const response = await apiGet<unknown>('me', result.accessToken)
        if (!isCurrentUser(response)) {
          throw new Error('Authorization service returned an invalid user profile.')
        }
        const currentUser = response
        if (!active) return
        setAccessToken(result.accessToken)
        setExpiresAt(result.expiresAt)
        setUser(currentUser)
        setStatus('authenticated')
        navigate(result.returnTo, { replace: true })
      })
      .catch((callbackError: unknown) => {
        if (!active) return
        clearCognitoSession()
        setError(
          callbackError instanceof Error
            ? callbackError.message
            : 'Sign-in failed. Please try again.',
        )
        setStatus('error')
      })

    return () => {
      active = false
    }
  }, [location.pathname, navigate])

  useEffect(() => {
    if (status !== 'authenticated' || expiresAt === undefined) return
    const timer = window.setTimeout(() => {
      clearCognitoSession()
      setAccessToken(undefined)
      setExpiresAt(undefined)
      setUser(undefined)
      setError('Your sign-in expired. Please sign in again.')
      setStatus('unauthenticated')
    }, Math.max(0, expiresAt - Date.now()))
    return () => window.clearTimeout(timer)
  }, [expiresAt, status])

  const signIn = useCallback(async (returnTo = '/dashboard') => {
    setError(undefined)
    await beginCognitoSignIn(returnTo)
  }, [])

  const signOut = useCallback(() => {
    clearCognitoSession()
    setAccessToken(undefined)
    setExpiresAt(undefined)
    setUser(undefined)
    setStatus('unauthenticated')
    redirectToCognitoLogout()
  }, [])

  const value = useMemo(
    () => ({ status, accessToken, expiresAt, user, error, signIn, signOut }),
    [status, accessToken, expiresAt, user, error, signIn, signOut],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
