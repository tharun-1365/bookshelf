/** Shapes returned by the backend. Mirror backend/app/schemas/*.py. */

export interface User {
  id: number
  email: string
  username: string
  shelf_public: boolean
  created_at: string
}

/** "reading" is labelled "Ongoing" / "Currently reading" in the UI. */
export type BookStatus = 'reading' | 'finished'

export interface Book {
  id: number
  title: string
  author: string
  status: BookStatus
  rating: number | null
  notes: string | null
  /** ISO date, e.g. "2026-11-02" */
  finished_on: string | null
  created_at: string
  updated_at: string
}

export interface BookPage {
  items: Book[]
  /** All entries on the shelf (finished + reading), not just this page. */
  total: number
  finished_count: number
  reading_count: number
  limit: number
  offset: number
}

/** What a logged-out visitor may see of a book: no notes. */
export interface PublicBook {
  id: number
  title: string
  author: string
  status: BookStatus
  rating: number | null
  finished_on: string | null
}

export interface PublicShelf {
  username: string
  items: PublicBook[]
  total: number
  finished_count: number
  reading_count: number
  limit: number
  offset: number
}
