import PortfolioPreview from './PortfolioPreview'

export default function AuthLayout({ tagline, preview, children }) {
  return (
    <div className="auth">
      <aside className="auth-panel">
        <p className="wordmark">Portfolio Site Maker</p>
        <PortfolioPreview {...preview} />
        <p className="tagline">{tagline}</p>
      </aside>
      <main className="auth-main">
        <div className="auth-form-wrap">{children}</div>
      </main>
    </div>
  )
}
