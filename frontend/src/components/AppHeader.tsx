import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router'
import { useAuth } from '../auth/AuthContext'
import styles from './AppHeader.module.css'
import { LogoMark } from './Logo'

/** Top bar for signed-in pages. */
export function AppHeader() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [busy, setBusy] = useState(false)

  async function handleLogout() {
    setBusy(true)
    try {
      await logout()
      navigate('/login', { replace: true })
    } finally {
      setBusy(false)
    }
  }

  return (
    <header className={styles.bar}>
      <div className={styles.inner}>
        <Link to="/shelf" className={styles.brand}>
          <LogoMark />
          Bookshelf
        </Link>
        <nav className={styles.nav} aria-label="Main">
          <NavLink to="/shelf" className={styles.navLink}>
            My shelf
          </NavLink>
          {user && (
            <NavLink to={`/u/${user.username}`} className={styles.navLink}>
              View public shelf
            </NavLink>
          )}
        </nav>
        <span className={styles.username}>@{user?.username}</span>
        <button type="button" className="btn btn-outline" onClick={handleLogout} disabled={busy}>
          Log out
        </button>
      </div>
    </header>
  )
}
