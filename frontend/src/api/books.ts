import { api } from './client'
import type { BookPage } from './types'

export const PAGE_SIZE = 20

export function listBooks(offset = 0, limit = PAGE_SIZE): Promise<BookPage> {
  return api.get<BookPage>(`/api/books?limit=${limit}&offset=${offset}`)
}
