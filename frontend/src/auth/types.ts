import type { UserRole } from '../navigation/navigation'

export interface CurrentUser {
  sub: string
  display_name: string
  email?: string
  roles: UserRole[]
  permissions: string[]
}

export type AuthenticationStatus =
  | 'loading'
  | 'authenticated'
  | 'unauthenticated'
  | 'error'
