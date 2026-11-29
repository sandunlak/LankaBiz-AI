import { createContext } from 'react'
import type { AuthenticationStatus, CurrentUser } from './types'

export interface AuthContextValue {
  status: AuthenticationStatus
  accessToken?: string
  expiresAt?: number
  user?: CurrentUser
  error?: string
  signIn: (returnTo?: string) => Promise<void>
  signOut: () => void
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined)
