import { api } from './client'
import type { Book, BookPage, BookStatus } from './types'

export const PAGE_SIZE = 20

/** Fields the user can set on a shelf entry. null clears an optional field. */
export interface BookInput {
  title: string
  author: string
  status: BookStatus
  rating: number | null
  notes: string | null
  finished_on: string | null
}

export function listBooks(offset = 0, limit = PAGE_SIZE): Promise<BookPage> {
  return api.get<BookPage>(`/api/books?limit=${limit}&offset=${offset}`)
}

export const getBook = (id: number) => api.get<Book>(`/api/books/${id}`)
export const createBook = (input: BookInput) => api.post<Book>('/api/books', input)
export const updateBook = (id: number, input: BookInput) => api.patch<Book>(`/api/books/${id}`, input)
export const deleteBook = (id: number) => api.delete(`/api/books/${id}`)
