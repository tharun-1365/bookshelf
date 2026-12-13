import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { AuthProvider } from './auth/AuthProvider'
import { GuestOnly, RequireAuth } from './auth/guards'
import { AuthPage } from './pages/AuthPage'
import { BookFormPage } from './pages/BookFormPage'
import { MyShelfPage } from './pages/MyShelfPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { PublicShelfPage } from './pages/PublicShelfPage'

/**
 * Route table.
 *   /login, /register     only for visitors without a session
 *   /shelf                the logged-in user's own shelf
 *   /shelf/new            add a book
 *   /shelf/:id/edit       edit a book
 *   /u/:username          public shelf, open to everyone
 *   /                     sends each visitor to /shelf or /login
 */
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route element={<GuestOnly />}>
            {/* key: switching tabs remounts the form, clearing old errors */}
            <Route path="/login" element={<AuthPage key="login" mode="login" />} />
            <Route path="/register" element={<AuthPage key="register" mode="register" />} />
          </Route>
          <Route element={<RequireAuth />}>
            <Route path="/shelf" element={<MyShelfPage />} />
            <Route path="/shelf/new" element={<BookFormPage key="new" />} />
            <Route path="/shelf/:id/edit" element={<BookFormPage key="edit" />} />
          </Route>
          <Route path="/u/:username" element={<PublicShelfPage />} />
          <Route path="/" element={<Navigate to="/shelf" replace />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
