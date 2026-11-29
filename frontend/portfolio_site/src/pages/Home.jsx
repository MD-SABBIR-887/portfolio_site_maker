import { useAuth } from '../auth/useAuth'

const GENDER_LABELS = {
  female: 'Female',
  male: 'Male',
  other: 'Other',
  prefer_not_to_say: 'Prefer not to say',
}

export default function Home() {
  const { user, logout } = useAuth()

  return (
    <div className="home">
      <header className="home-bar">
        <p className="wordmark">Portfolio Site Maker</p>
        <button type="button" className="ghost" onClick={logout}>
          Log out
        </button>
      </header>
      <main className="home-main">
        <h1>Hi, {user.username}.</h1>
        <p className="lede">You're signed in. The portfolio builder comes next.</p>
        <dl className="account">
          <div>
            <dt>Email</dt>
            <dd>{user.email}</dd>
          </div>
          <div>
            <dt>Gender</dt>
            <dd>{GENDER_LABELS[user.gender] || 'Not set'}</dd>
          </div>
        </dl>
      </main>
    </div>
  )
}
