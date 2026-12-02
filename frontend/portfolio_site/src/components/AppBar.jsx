import { Link } from 'react-router-dom'
import { useAuth } from '../auth/useAuth'

/** Frosted top bar. `children` go in the middle (editor title, actions). */
export default function AppBar({ children }) {
  const { user, logout } = useAuth()
  return (
    <header className="appbar">
      <Link to="/" className="wordmark appbar-mark">
        Portfolio Site Maker
      </Link>
      <div className="appbar-middle">{children}</div>
      <div className="appbar-user">
        <span className="user-chip" title={user?.email}>
          {user?.username}
        </span>
        <button type="button" className="btn btn-quiet btn-sm" onClick={logout}>
          Log out
        </button>
      </div>
    </header>
  )
}
