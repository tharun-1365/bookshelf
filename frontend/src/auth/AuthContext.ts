import { createContext, useContext } from 'react'
import type { Credentials, Registration } from '../api/auth'
import type { User } from '../api/types'

export interface AuthState {
  /** "loading" until the first /api/auth/me check finishes. */
  status: 'loading' | 'ready'
  user: User | null
  login: (credentials: Credentials) => Promise<void>
  register: (registration: Registration) => Promise<void>
  logout: () => Promise<void>
  /** Switches the public shelf on or off for the logged-in user. */
  setShelfPublic: (shelfPublic: boolean) => Promise<void>
}

export const AuthContext = createContext<AuthState | null>(null)

export function useAuth(): AuthState {
  const value = useContext(AuthContext)
  if (value === null) {
    throw new Error('useAuth must be used inside <AuthProvider>')
  }
  return value
}
