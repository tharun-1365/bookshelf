/** Shapes returned by the backend. Mirror backend/app/schemas/*.py. */

export interface User {
  id: number
  email: string
  username: string
  shelf_public: boolean
  created_at: string
}

export interface Book {
  id: number
  title: string
  author: string
  rating: number | null
  notes: string | null
  /** ISO date, e.g. "2026-11-02" */
  finished_on: string | null
  created_at: string
  updated_at: string
}

export interface BookPage {
  items: Book[]
  total: number
  limit: number
  offset: number
}
