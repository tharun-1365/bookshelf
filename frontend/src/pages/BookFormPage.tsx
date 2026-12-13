import { useEffect, useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { createBook, getBook, updateBook, type BookInput } from '../api/books'
import { ApiError } from '../api/client'
import { AppHeader } from '../components/AppHeader'
import { StarPicker } from '../components/StarPicker'
import { Switch } from '../components/Switch'
import styles from './BookFormPage.module.css'

type FieldErrors = Partial<Record<'title' | 'author' | 'notes' | 'finished_on' | 'rating', string>>

const NOTES_LIMIT = 10_000

/** Same limits as backend/app/schemas/book.py. */
function validate(title: string, author: string, notes: string): FieldErrors {
  const errors: FieldErrors = {}
  if (title.length === 0) errors.title = 'Enter the title.'
  else if (title.length > 300) errors.title = 'Keep the title under 300 characters.'
  if (author.length === 0) errors.author = 'Enter the author.'
  else if (author.length > 200) errors.author = 'Keep the author under 200 characters.'
  if (notes.length > NOTES_LIMIT) errors.notes = 'Keep notes under 10,000 characters.'
  return errors
}

/**
 * One page for both "add" (/shelf/new) and "edit" (/shelf/:id/edit).
 * In edit mode it first loads the entry; another user's id or a missing id
 * both come back as 404 from the API.
 */
export function BookFormPage() {
  const params = useParams()
  const navigate = useNavigate()
  const bookId = params.id === undefined ? null : Number(params.id)
  const isEdit = bookId !== null

  const idIsValid = bookId === null || (Number.isInteger(bookId) && bookId > 0)

  const [loadState, setLoadState] = useState<'loading' | 'ready' | 'missing'>(
    !isEdit ? 'ready' : idIsValid ? 'loading' : 'missing',
  )
  const [title, setTitle] = useState('')
  const [author, setAuthor] = useState('')
  const [rating, setRating] = useState<number | null>(null)
  const [finishedOn, setFinishedOn] = useState('')
  // "Ongoing": still reading. Stored as status "reading"; no finish date then.
  const [ongoing, setOngoing] = useState(false)
  const [notes, setNotes] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (bookId === null || !idIsValid) return
    let cancelled = false
    getBook(bookId)
      .then((book) => {
        if (cancelled) return
        setTitle(book.title)
        setAuthor(book.author)
        setRating(book.rating)
        setOngoing(book.status === 'reading')
        setFinishedOn(book.finished_on ?? '')
        setNotes(book.notes ?? '')
        setLoadState('ready')
      })
      .catch(() => {
        if (!cancelled) setLoadState('missing')
      })
    return () => {
      cancelled = true
    }
  }, [bookId, idIsValid])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const cleanTitle = title.trim()
    const cleanAuthor = author.trim()
    const cleanNotes = notes.trim()

    const problems = validate(cleanTitle, cleanAuthor, cleanNotes)
    setFieldErrors(problems)
    setFormError(null)
    if (Object.keys(problems).length > 0) return

    const input: BookInput = {
      title: cleanTitle,
      author: cleanAuthor,
      rating,
      notes: cleanNotes === '' ? null : cleanNotes,
      status: ongoing ? 'reading' : 'finished',
      // The date typed earlier stays in the form if the switch is flipped back.
      finished_on: ongoing || finishedOn === '' ? null : finishedOn,
    }

    setSaving(true)
    try {
      if (bookId === null) {
        await createBook(input)
      } else {
        await updateBook(bookId, input)
      }
      navigate('/shelf')
    } catch (error) {
      if (error instanceof ApiError) {
        setFieldErrors(error.fieldErrors)
        setFormError(error.message)
      } else {
        setFormError('Something went wrong. Please try again.')
      }
      setSaving(false)
    }
  }

  return (
    <>
      <AppHeader />
      <main className={styles.main}>
        <Link to="/shelf" className={styles.back}>
          Back to my shelf
        </Link>

        {loadState === 'loading' && <p className="page-status">Loading the book...</p>}

        {loadState === 'missing' && (
          <p className="alert" role="alert">
            This book is not on your shelf.
          </p>
        )}

        {loadState === 'ready' && (
          <>
            <h1 className={styles.title}>{isEdit ? 'Edit book' : 'Add a book'}</h1>
            <p className={styles.lead}>Only title and author are required.</p>

            <form className={styles.form} onSubmit={handleSubmit} noValidate>
              {formError && (
                <p className="alert" role="alert">
                  {formError}
                </p>
              )}

              <div className="field">
                <label className="label" htmlFor="title">
                  Title
                </label>
                <input
                  id="title"
                  className="input"
                  type="text"
                  maxLength={300}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  aria-invalid={fieldErrors.title ? true : undefined}
                  aria-describedby={fieldErrors.title ? 'title-error' : undefined}
                />
                {fieldErrors.title && (
                  <p id="title-error" className="field-error">
                    {fieldErrors.title}
                  </p>
                )}
              </div>

              <div className="field">
                <label className="label" htmlFor="author">
                  Author
                </label>
                <input
                  id="author"
                  className="input"
                  type="text"
                  maxLength={200}
                  value={author}
                  onChange={(e) => setAuthor(e.target.value)}
                  aria-invalid={fieldErrors.author ? true : undefined}
                  aria-describedby={fieldErrors.author ? 'author-error' : undefined}
                />
                {fieldErrors.author && (
                  <p id="author-error" className="field-error">
                    {fieldErrors.author}
                  </p>
                )}
              </div>

              <div className="field">
                <Switch checked={ongoing} onChange={setOngoing} label="Ongoing" />
                <p className="hint">
                  {ongoing
                    ? 'Marked as currently reading. Switch this off when you finish the book.'
                    : 'Switch on if you are still reading this book.'}
                </p>
              </div>

              <div className={styles.pair}>
                <div className="field">
                  <span className="label" id="rating-label">
                    Rating <span className={styles.optional}>(optional)</span>
                  </span>
                  <StarPicker value={rating} onChange={setRating} labelledBy="rating-label" />
                  <p className="hint">
                    {rating === null
                      ? 'Not rated'
                      : `${rating} of 5. Select the same star again to clear.`}
                  </p>
                </div>

                {!ongoing && (
                  <div className="field">
                    <label className="label" htmlFor="finished">
                      Finished on <span className={styles.optional}>(optional)</span>
                    </label>
                    <input
                      id="finished"
                      className="input"
                      type="date"
                      value={finishedOn}
                      onChange={(e) => setFinishedOn(e.target.value)}
                      aria-invalid={fieldErrors.finished_on ? true : undefined}
                    />
                    {fieldErrors.finished_on && <p className="field-error">{fieldErrors.finished_on}</p>}
                  </div>
                )}
              </div>

              <div className="field">
                <label className="label" htmlFor="notes">
                  Notes <span className={styles.optional}>(optional)</span>
                </label>
                <textarea
                  id="notes"
                  className={`input ${styles.notes}`}
                  rows={5}
                  maxLength={NOTES_LIMIT}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  aria-invalid={fieldErrors.notes ? true : undefined}
                  aria-describedby="notes-hint"
                />
                {fieldErrors.notes ? (
                  <p id="notes-hint" className="field-error">
                    {fieldErrors.notes}
                  </p>
                ) : (
                  <p id="notes-hint" className="hint">
                    Private. Notes never appear on your public shelf.
                  </p>
                )}
              </div>

              <div className={styles.actions}>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? 'Saving...' : isEdit ? 'Save changes' : 'Save book'}
                </button>
                <Link to="/shelf" className={styles.cancel}>
                  Cancel
                </Link>
              </div>
            </form>
          </>
        )}
      </main>
    </>
  )
}
