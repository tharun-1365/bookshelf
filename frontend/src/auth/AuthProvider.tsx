import { useEffect, useMemo, useState, type ReactNode } from 'react'
import * as authApi from '../api/auth'
import type { User } from '../api/types'
import { AuthContext, type AuthState } from './AuthContext'

/**
 * Holds "who is logged in" for the whole app.
 *
 * The session itself lives in an httpOnly cookie that JavaScript cannot read,
 * so the only way to know whether a session exists is to ask the server:
 * on first load this calls GET /api/auth/me once.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<AuthState['status']>('loading')
  const [user, setUser] = useState<User | null>(null)

  useEffect(() => {
    let cancelled = false
    authApi
      .fetchCurrentUser()
      .then((current) => {
        if (!cancelled) setUser(current)
      })
      .catch(() => {
        // Backend unreachable: treat as logged out; pages show their own errors.
        if (!cancelled) setUser(null)
      })
      .finally(() => {
        if (!cancelled) setStatus('ready')
      })
    return () => {
      cancelled = true
    }
  }, [])

  const value = useMemo<AuthState>(
    () => ({
      status,
      user,
      login: async (credentials) => setUser(await authApi.login(credentials)),
      register: async (registration) => setUser(await authApi.register(registration)),
      logout: async () => {
        await authApi.logout()
        setUser(null)
      },
      setShelfPublic: async (shelfPublic) => setUser(await authApi.updateVisibility(shelfPublic)),
    }),
    [status, user],
  )

  return <AuthContext value={value}>{children}</AuthContext>
}
