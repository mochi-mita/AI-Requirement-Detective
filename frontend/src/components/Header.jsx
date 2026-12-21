export default function Header() {
  return (
    <header className="app-header">
      <div className="header-inner">
        <div className="brand-row">
          <span className="brand-mark" aria-hidden="true">
            §
          </span>
          <div>
            <h1 className="app-title">AI Requirement Detective</h1>
            <p className="app-subtitle">
              Find hidden requirements, ambiguity and technical risks before development begins.
            </p>
          </div>
        </div>
      </div>
    </header>
  )
}
