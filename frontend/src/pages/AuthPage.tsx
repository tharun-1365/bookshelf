import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { LogoMark } from '../components/Logo'
import styles from './AuthPage.module.css'

type Mode = 'login' | 'register'
type FieldErrors = Partial<Record<'email' | 'username' | 'password', string>>

const USERNAME_PATTERN = /^[a-z0-9_]{3,30}$/
const EMAIL_PATTERN = /^\S+@\S+\.\S+$/

/** Same rules as the backend, checked first in the browser for instant feedback. */
function validate(mode: Mode, email: string, username: string, password: string): FieldErrors {
  const errors: FieldErrors = {}
  if (!EMAIL_PATTERN.test(email)) {
    errors.email = 'Enter a valid email address.'
  }
  if (mode === 'register' && !USERNAME_PATTERN.test(username)) {
    errors.username = 'Use 3 to 30 lowercase letters, numbers or underscores.'
  }
  if (mode === 'register' && (password.length < 8 || password.length > 128)) {
    errors.password = 'Use between 8 and 128 characters.'
  } else if (password.length === 0) {
    errors.password = 'Enter your password.'
  }
  return errors
}

/** Turns a failed request into messages for the form. */
function describeFailure(mode: Mode, error: unknown): { form?: string; fields: FieldErrors } {
  if (!(error instanceof ApiError)) {
    return { form: 'Something went wrong. Please try again.', fields: {} }
  }
  if (mode === 'login' && error.status === 401) {
    return { form: 'Email or password is incorrect.', fields: {} }
  }
  if (error.status === 409 && error.message.includes('email')) {
    return { fields: { email: 'An account with this email already exists.' } }
  }
  if (error.status === 409 && error.message.includes('username')) {
    return { fields: { username: 'That username is taken.' } }
  }
  if (error.status === 422) {
    return { form: error.message, fields: error.fieldErrors }
  }
  return { form: error.message, fields: {} }
}

export function AuthPage({ mode }: { mode: Mode }) {
  const auth = useAuth()
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const isRegister = mode === 'register'

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const cleanEmail = email.trim().toLowerCase()
    const cleanUsername = username.trim().toLowerCase()

    const problems = validate(mode, cleanEmail, cleanUsername, password)
    setFieldErrors(problems)
    setFormError(null)
    if (Object.keys(problems).length > 0) return

    setSubmitting(true)
    try {
      if (isRegister) {
        await auth.register({ email: cleanEmail, username: cleanUsername, password })
      } else {
        await auth.login({ email: cleanEmail, password })
      }
      // On success the route guard sees a user and redirects to the shelf.
    } catch (error) {
      const failure = describeFailure(mode, error)
      setFieldErrors(failure.fields)
      setFormError(failure.form ?? null)
      setSubmitting(false)
    }
  }

  return (
    <div className={styles.page}>
      <section className={styles.pitch}>
        <div className={styles.brand}>
          <LogoMark size={26} />
          Bookshelf
        </div>
        <div className={styles.pitchBody}>
          <h1 className={styles.headline}>Keep a shelf of every book you finish.</h1>
          <ul className={styles.points}>
            <li>Record the title, author, your rating and the day you finished.</li>
            <li>Keep private notes that only you can read.</li>
            <li>Share one public link to your whole shelf.</li>
          </ul>
        </div>
        <p className={styles.pitchFoot}>Your shelf is public only while you keep it switched on.</p>
      </section>

      <main className={styles.formSide}>
        <div className={styles.formBox}>
          <nav className={styles.tabs} aria-label="Account">
            <Link to="/login" className={styles.tab} aria-current={isRegister ? undefined : 'page'}>
              Sign in
            </Link>
            <Link to="/register" className={styles.tab} aria-current={isRegister ? 'page' : undefined}>
              Create account
            </Link>
          </nav>

          <h2 className={styles.formTitle}>{isRegister ? 'Start your shelf' : 'Welcome back'}</h2>

          {formError && (
            <p className="alert" role="alert">
              {formError}
            </p>
          )}

          <form className={styles.form} onSubmit={handleSubmit} noValidate>
            <div className="field">
              <label className="label" htmlFor="email">
                Email
              </label>
              <input
                id="email"
                className="input"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                aria-invalid={fieldErrors.email ? true : undefined}
                aria-describedby={fieldErrors.email ? 'email-error' : undefined}
              />
              {fieldErrors.email && (
                <p id="email-error" className="field-error">
                  {fieldErrors.email}
                </p>
              )}
            </div>

            {isRegister && (
              <div className="field">
                <label className="label" htmlFor="username">
                  Username
                </label>
                <input
                  id="username"
                  className="input"
                  type="text"
                  autoComplete="username"
                  autoCapitalize="none"
                  spellCheck={false}
                  maxLength={30}
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  aria-invalid={fieldErrors.username ? true : undefined}
                  aria-describedby="username-hint"
                />
                {fieldErrors.username ? (
                  <p id="username-hint" className="field-error">
                    {fieldErrors.username}
                  </p>
                ) : (
                  <p id="username-hint" className="hint">
                    3 to 30 characters: lowercase letters, numbers, underscore. Your shelf lives at
                    /u/username.
                  </p>
                )}
              </div>
            )}

            <div className="field">
              <label className="label" htmlFor="password">
                Password
              </label>
              <input
                id="password"
                className="input"
                type="password"
                autoComplete={isRegister ? 'new-password' : 'current-password'}
                maxLength={128}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                aria-invalid={fieldErrors.password ? true : undefined}
                aria-describedby={isRegister || fieldErrors.password ? 'password-hint' : undefined}
              />
              {fieldErrors.password ? (
                <p id="password-hint" className="field-error">
                  {fieldErrors.password}
                </p>
              ) : (
                isRegister && (
                  <p id="password-hint" className="hint">
                    At least 8 characters.
                  </p>
                )
              )}
            </div>

            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Please wait...' : isRegister ? 'Create account' : 'Sign in'}
            </button>
          </form>
        </div>
      </main>
    </div>
  )
}
