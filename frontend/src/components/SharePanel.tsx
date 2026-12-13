import { useState } from 'react'
import { Link } from 'react-router'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import styles from './SharePanel.module.css'

/** Public link, copy button, and the public/hidden switch for the owner. */
export function SharePanel() {
  const { user, setShelfPublic } = useAuth()
  const [busy, setBusy] = useState(false)
  const [copied, setCopied] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (user === null) return null

  const path = `/u/${user.username}`
  const fullUrl = `${window.location.origin}${path}`
  const isPublic = user.shelf_public

  async function toggle() {
    setBusy(true)
    setError(null)
    try {
      await setShelfPublic(!isPublic)
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : 'Could not change visibility.')
    } finally {
      setBusy(false)
    }
  }

  async function copy() {
    setError(null)
    try {
      await navigator.clipboard.writeText(fullUrl)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setError('Copying is blocked by the browser. Select the link and copy it manually.')
    }
  }

  return (
    <section className={styles.panel}>
      <div className={styles.linkBlock}>
        <h2 className={styles.heading}>Public shelf link</h2>
        {isPublic ? (
          <Link to={path} className={styles.url}>
            {fullUrl}
          </Link>
        ) : (
          <p className={styles.urlOff}>{fullUrl}</p>
        )}
      </div>
      <div className={styles.controls}>
        <button
          type="button"
          role="switch"
          aria-checked={isPublic}
          className={styles.switch}
          onClick={toggle}
          disabled={busy}
        >
          <span aria-hidden="true" className={styles.track} data-on={isPublic}>
            <span className={styles.knob} />
          </span>
          {isPublic ? 'Visible to anyone with the link' : 'Hidden from everyone but you'}
        </button>
        <button type="button" className="btn btn-outline" onClick={copy} disabled={!isPublic}>
          {copied ? 'Copied' : 'Copy link'}
        </button>
      </div>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
    </section>
  )
}
