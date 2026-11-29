const PRONOUNS = { female: 'she/her', male: 'he/him' }

/**
 * A paper cut-out mock of the portfolio the user is about to build.
 * Purely decorative; the name and pronoun follow what the user types.
 */
export default function PortfolioPreview({ name, gender, role = 'Designer & developer' }) {
  const pronoun = PRONOUNS[gender]
  const shown = name?.trim() || 'your name'

  return (
    <div className="sheet" aria-hidden="true">
      <div className="piece piece-hero">
        <span className="tape" />
        <span className="piece-kind">hero</span>
        <p className={`hero-name${name?.trim() ? '' : ' is-placeholder'}`}>
          {shown}
          <span className="caret" />
        </p>
        <p className="hero-role">
          {role}
          {pronoun && <span className="pronoun">{pronoun}</span>}
        </p>
      </div>

      <div className="piece piece-skills">
        <span className="piece-kind">skills</span>
        <ul className="chips">
          <li>React</li>
          <li>Django</li>
          <li>Figma</li>
          <li>Copywriting</li>
          <li>PostgreSQL</li>
        </ul>
      </div>

      <div className="piece piece-projects">
        <span className="piece-kind">projects</span>
        <div className="thumbs">
          <div className="thumb thumb-a">
            <span />
          </div>
          <div className="thumb thumb-b">
            <span />
          </div>
        </div>
        <div className="lines">
          <i />
          <i />
        </div>
      </div>
    </div>
  )
}
