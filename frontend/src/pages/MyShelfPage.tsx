import { useEffect, useState } from 'react'
import { listBooks } from '../api/books'
import { ApiError } from '../api/client'
import type { Book } from '../api/types'
import { AppHeader } from '../components/AppHeader'
import { coverColor, formatDate } from '../components/format'
import { Stars } from '../components/Stars'
import styles from './MyShelfPage.module.css'

type LoadState = 'loading' | 'ready' | 'error'

function LockIcon() {
  return (
    <svg
      aria-hidden="true"
      className={styles.lock}
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <rect x="5" y="11" width="14" height="9" rx="2" />
      <path d="M8 11V8a4 4 0 0 1 8 0v3" />
    </svg>
  )
}

function BookRow({ book }: { book: Book }) {
  return (
    <li className={styles.row}>
      <div aria-hidden="true" className={styles.swatch} style={{ background: coverColor(book.title) }} />
      <div className={styles.titleBlock}>
        <h3 className={styles.title}>{book.title}</h3>
        <p className={styles.muted}>{book.author}</p>
      </div>
      <div className={styles.metaBlock}>
        <p>
          <Stars rating={book.rating} />
        </p>
        <p>{book.finished_on ? `Finished ${formatDate(book.finished_on)}` : 'No finish date'}</p>
      </div>
      <div className={styles.noteBlock}>
        {book.notes ? (
          <p className={styles.note}>
            <LockIcon />
            <span>{book.notes}</span>
          </p>
        ) : (
          <p className={styles.muted}>No note</p>
        )}
      </div>
    </li>
  )
}

export function MyShelfPage() {
  const [state, setState] = useState<LoadState>('loading')
  const [books, setBooks] = useState<Book[]>([])
  const [total, setTotal] = useState(0)
  const [error, setError] = useState<string | null>(null)
  const [loadingMore, setLoadingMore] = useState(false)
  const [attempt, setAttempt] = useState(0)

  // First page. Re-runs when "Try again" bumps `attempt`.
  useEffect(() => {
    let cancelled = false
    listBooks(0)
      .then((page) => {
        if (cancelled) return
        setBooks(page.items)
        setTotal(page.total)
        setState('ready')
      })
      .catch((cause: unknown) => {
        if (cancelled) return
        setError(cause instanceof ApiError ? cause.message : 'Could not load your shelf.')
        setState('error')
      })
    return () => {
      cancelled = true
    }
  }, [attempt])

  function retry() {
    setState('loading')
    setError(null)
    setAttempt((n) => n + 1)
  }

  async function showMore() {
    setLoadingMore(true)
    setError(null)
    try {
      const page = await listBooks(books.length)
      setBooks((current) => [...current, ...page.items])
      setTotal(page.total)
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not load more books.')
    } finally {
      setLoadingMore(false)
    }
  }

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <section className={styles.heading}>
          <h1 className={styles.pageTitle}>My shelf</h1>
          {state === 'ready' && (
            <p className={styles.count}>
              {total} {total === 1 ? 'book' : 'books'} finished
            </p>
          )}
        </section>

        {state === 'loading' && <p className="page-status">Loading your shelf...</p>}

        {state === 'error' && (
          <div className={styles.errorBox}>
            <p className="alert" role="alert">
              {error}
            </p>
            <button type="button" className="btn btn-outline" onClick={retry}>
              Try again
            </button>
          </div>
        )}

        {state === 'ready' && books.length === 0 && (
          <section className={styles.empty}>
            <h2 className={styles.emptyTitle}>No books on your shelf yet</h2>
            <p className={styles.muted}>Books you finish will be listed here, most recent first.</p>
          </section>
        )}

        {state === 'ready' && books.length > 0 && (
          <section className={styles.card}>
            <div className={styles.cardHead}>
              <h2 className={styles.cardLabel}>Finished books</h2>
              <p className={styles.muted}>Most recently finished first</p>
            </div>
            <ul className={styles.list}>
              {books.map((book) => (
                <BookRow key={book.id} book={book} />
              ))}
            </ul>
            <div className={styles.cardFoot}>
              <p className={styles.muted}>
                Showing {books.length} of {total}
              </p>
              {books.length < total && (
                <button type="button" className="btn btn-outline" onClick={showMore} disabled={loadingMore}>
                  {loadingMore ? 'Loading...' : 'Show more'}
                </button>
              )}
            </div>
            {error && (
              <p className="alert" role="alert">
                {error}
              </p>
            )}
          </section>
        )}
      </main>
    </>
  )
}
