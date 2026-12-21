import { LogoIcon } from './Icons.jsx'

export default function Header({ showBackAction, onBackToInput }) {
  return (
    <header className="app-header">
      <div className="header-inner">
        <div className="brand-row">
          <span className="brand-mark" aria-hidden="true">
            <LogoIcon />
          </span>
          <div className="brand-text">
            <div className="brand-title-row">
              <h1 className="app-title">AI Requirement Detective</h1>
              <span className="ai-badge">AI-Assisted Analysis</span>
            </div>
            <p className="app-subtitle">Requirements intelligence for software project briefs</p>
          </div>
        </div>

        {showBackAction && (
          <button type="button" className="secondary-button" onClick={onBackToInput}>
            Analyse Another Project
          </button>
        )}
      </div>
    </header>
  )
}
