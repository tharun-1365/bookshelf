import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import { AuthProvider } from './auth/AuthProvider'
import { GuestOnly, RequireAuth } from './auth/guards'
import { AuthPage } from './pages/AuthPage'
import { MyShelfPage } from './pages/MyShelfPage'
import { NotFoundPage } from './pages/NotFoundPage'

/**
 * Route table.
 *   /login, /register  only for visitors without a session
 *   /shelf             only for a logged-in user
 *   /                  sends each visitor to the right one of the above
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
          </Route>
          <Route path="/" element={<Navigate to="/shelf" replace />} />
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
