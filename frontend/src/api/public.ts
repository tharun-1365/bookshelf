import { api } from './client'
import type { PublicShelf } from './types'
import { PAGE_SIZE } from './books'

export function getPublicShelf(username: string, offset = 0, limit = PAGE_SIZE): Promise<PublicShelf> {
  return api.get<PublicShelf>(
    `/api/users/${encodeURIComponent(username)}/shelf?limit=${limit}&offset=${offset}`,
  )
}
