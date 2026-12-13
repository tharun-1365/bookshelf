import { api, ApiError } from './client'
import type { User } from './types'

export interface Credentials {
  email: string
  password: string
}

export interface Registration extends Credentials {
  username: string
}

/** The logged-in user, or null when there is no valid session. */
export async function fetchCurrentUser(): Promise<User | null> {
  try {
    return await api.get<User>('/api/auth/me')
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return null
    }
    throw error
  }
}

export const login = (body: Credentials) => api.post<User>('/api/auth/login', body)
export const register = (body: Registration) => api.post<User>('/api/auth/register', body)
export const logout = () => api.post<void>('/api/auth/logout')
export const updateVisibility = (shelfPublic: boolean) =>
  api.patch<User>('/api/auth/me', { shelf_public: shelfPublic })
