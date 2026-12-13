import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router'
import { ApiError } from '../api/client'
import { getPublicShelf } from '../api/public'
import type { PublicBook } from '../api/types'
import { useAuth } from '../auth/AuthContext'
import { BookCover } from '../components/BookCover'
import { formatDate, shelfSummary } from '../components/format'
import { LogoMark } from '../components/Logo'
import { Stars } from '../components/Stars'
import styles from './PublicShelfPage.module.css'

type LoadState = 'loading' | 'ready' | 'missing' | 'error'

/**
 * /u/:username - the page a shelf owner shares. Needs no login.
 * The API answers 404 both for unknown users and for hidden shelves,
 * so this page cannot tell those apart either (by design).
 */
export function PublicShelfPage() {
  const username = (useParams().username ?? '').toLowerCase()
  // key: navigating from one shelf to another remounts the view, so its
  // state starts fresh at "loading" without resetting it by hand.
  return <PublicShelfView key={username} username={username} />
}

function PublicShelfView({ username }: { username: string }) {
  const { user } = useAuth()
  const isOwner = user !== null && user.username === username

  const [state, setState] = useState<LoadState>('loading')
  const [books, setBooks] = useState<PublicBook[]>([])
  const [total, setTotal] = useState(0)
  const [finishedCount, setFinishedCount] = useState(0)
  const [readingCount, setReadingCount] = useState(0)
  const [loadingMore, setLoadingMore] = useState(false)
  const [copied, setCopied] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    getPublicShelf(username)
      .then((shelf) => {
        if (cancelled) return
        setBooks(shelf.items)
        setTotal(shelf.total)
        setFinishedCount(shelf.finished_count)
        setReadingCount(shelf.reading_count)
        setState('ready')
      })
      .catch((cause: unknown) => {
        if (cancelled) return
        setState(cause instanceof ApiError && cause.status === 404 ? 'missing' : 'error')
      })
    return () => {
      cancelled = true
    }
  }, [username])

  async function showMore() {
    setLoadingMore(true)
    setNotice(null)
    try {
      const shelf = await getPublicShelf(username, books.length)
      setBooks((current) => [...current, ...shelf.items])
      setTotal(shelf.total)
      setFinishedCount(shelf.finished_count)
      setReadingCount(shelf.reading_count)
    } catch {
      setNotice('Could not load more books.')
    } finally {
      setLoadingMore(false)
    }
  }

  async function copyLink() {
    setNotice(null)
    try {
      await navigator.clipboard.writeText(window.location.href)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setNotice('Copying is blocked by the browser. Copy the address from the address bar.')
    }
  }

  return (
    <div className={styles.page}>
      <header className={styles.top}>
        <Link to="/" className={styles.brand}>
          <LogoMark />
          Bookshelf
        </Link>
        <nav className={styles.topNav} aria-label="Account">
          {user ? (
            <Link to="/shelf" className="btn btn-outline">
              My shelf
            </Link>
          ) : (
            <>
              <Link to="/login" className={styles.signIn}>
                Sign in
              </Link>
              <Link to="/register" className="btn btn-primary">
                Create your shelf
              </Link>
            </>
          )}
        </nav>
      </header>

      <main className={styles.main}>
        {state === 'loading' && <p className="page-status">Loading the shelf...</p>}

        {state === 'error' && (
          <p className="alert" role="alert">
            The shelf could not be loaded. Check that the server is running and try again.
          </p>
        )}

        {state === 'missing' && (
          <section className={styles.missing}>
            <h1 className={styles.missingTitle}>Shelf not available</h1>
            {isOwner ? (
              <p>
                Your shelf is hidden. Switch it to public on <Link to="/shelf">My shelf</Link> to share
                it.
              </p>
            ) : (
              <p>There is no public shelf at this address. It may be hidden or the name may be wrong.</p>
            )}
          </section>
        )}

        {state === 'ready' && (
          <>
            <section className={styles.hero}>
              <div className={styles.who}>
                <div aria-hidden="true" className={styles.avatar}>
                  {username.charAt(0).toUpperCase()}
                </div>
                <div>
                  <h1 className={styles.name}>{username}'s shelf</h1>
                  <p className={styles.sub}>
                    @{username} · {shelfSummary(finishedCount, readingCount)}
                  </p>
                </div>
              </div>
              <button type="button" className="btn btn-outline" onClick={copyLink}>
                {copied ? 'Copied' : 'Copy shelf link'}
              </button>
            </section>

            {notice && (
              <p className="alert" role="alert">
                {notice}
              </p>
            )}

            {books.length === 0 ? (
              <p className="page-status">No books on this shelf yet.</p>
            ) : (
              <>
                <div className={styles.listHead}>
                  <h2 className={styles.listLabel}>Books</h2>
                  <p className={styles.muted}>Currently reading first, then most recently finished</p>
                </div>
                <ul className={styles.grid}>
                  {books.map((book) => (
                    <li key={book.id} className={styles.card}>
                      <BookCover title={book.title} author={book.author} />
                      <div>
                        <h3 className={styles.bookTitle}>{book.title}</h3>
                        <p className={styles.muted}>{book.author}</p>
                        {/* No rating: show nothing at all, not "Not rated". */}
                        {book.rating !== null && (
                          <p className={styles.meta}>
                            <Stars rating={book.rating} />
                          </p>
                        )}
                        {book.status === 'reading' ? (
                          <p className={styles.metaLine}>
                            <span className="badge">Currently reading</span>
                          </p>
                        ) : (
                          book.finished_on && (
                            <p className={styles.metaLine}>Finished {formatDate(book.finished_on)}</p>
                          )
                        )}
                      </div>
                    </li>
                  ))}
                </ul>
                {books.length < total && (
                  <div className={styles.more}>
                    <p className={styles.muted}>
                      Showing {books.length} of {total}
                    </p>
                    <button type="button" className="btn btn-outline" onClick={showMore} disabled={loadingMore}>
                      {loadingMore ? 'Loading...' : 'Show more'}
                    </button>
                  </div>
                )}
              </>
            )}
          </>
        )}
      </main>

      <footer className={styles.footer}>
        <p>
          A public shelf shows titles, authors, ratings and finish dates. Notes stay private to the
          owner.
        </p>
      </footer>
    </div>
  )
}
