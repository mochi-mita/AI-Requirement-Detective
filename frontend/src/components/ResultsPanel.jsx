import { useState } from 'react'
import {
  AmbiguityIcon,
  HiddenIcon,
  MissingIcon,
  OverviewIcon,
  QuestionsIcon,
  RequirementsIcon,
  RiskIcon,
} from './Icons.jsx'

function buildHighlightedSegments(text, ambiguities) {
  const chars = Array.from(text)
  const sorted = [...ambiguities]
    .filter(
      (item) =>
        typeof item.start === 'number' &&
        typeof item.end === 'number' &&
        item.start >= 0 &&
        item.end > item.start &&
        item.end <= chars.length,
    )
    .sort((a, b) => a.start - b.start || a.end - b.end)

  const segments = []
  let cursor = 0

  for (let i = 0; i < sorted.length; i += 1) {
    const amb = sorted[i]
    if (amb.start < cursor) continue
    if (amb.start > cursor) {
      segments.push({
        type: 'text',
        key: `text-${cursor}-${amb.start}`,
        content: chars.slice(cursor, amb.start).join(''),
      })
    }
    segments.push({
      type: 'ambiguity',
      key: `amb-${amb.start}-${amb.end}`,
      content: chars.slice(amb.start, amb.end).join(''),
      ambiguity: amb,
    })
    cursor = amb.end
  }

  if (cursor < chars.length) {
    segments.push({
      type: 'text',
      key: `text-${cursor}-${chars.length}`,
      content: chars.slice(cursor).join(''),
    })
  }

  return segments
}

function groupHiddenByTrigger(hiddenRequirements) {
  const groups = new Map()
  for (const item of hiddenRequirements) {
    const key = item.because || 'General'
    if (!groups.has(key)) {
      groups.set(key, [])
    }
    groups.get(key).push(item.text)
  }
  return Array.from(groups.entries())
}

export default function ResultsPanel({
  result,
  analyzedText,
  selectedAmbiguity,
  onSelectAmbiguity,
  onBackToInput,
}) {
  const [activeSection, setActiveSection] = useState('overview')
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const [copyStatus, setCopyStatus] = useState('idle')

  const confidencePct = Math.round((result.domain?.confidence ?? 0) * 100)
  const highRisks = result.risks.filter((r) => r.level === 'high')
  const highAmbiguities = result.ambiguities.filter((a) => a.impact === 'high')
  const hiddenGroups = groupHiddenByTrigger(result.hidden_requirements)
  const segments = buildHighlightedSegments(analyzedText, result.ambiguities)

  const navItems = [
    { id: 'overview', label: 'Overview', icon: OverviewIcon, count: null },
    { id: 'requirements', label: 'Explicit Requirements', icon: RequirementsIcon, count: result.requirements.length },
    { id: 'hidden', label: 'Hidden Requirements', icon: HiddenIcon, count: result.hidden_requirements.length },
    { id: 'missing', label: 'Missing Information', icon: MissingIcon, count: result.missing.length },
    { id: 'ambiguities', label: 'Ambiguities', icon: AmbiguityIcon, count: result.ambiguities.length },
    { id: 'risks', label: 'Technical Risks', icon: RiskIcon, count: result.risks.length },
    { id: 'questions', label: 'Client Questions', icon: QuestionsIcon, count: result.questions.length },
  ]

  const handleSelectSection = (sectionId) => {
    setActiveSection(sectionId)
    setMobileNavOpen(false)
  }

  const handleCopyQuestions = async () => {
    if (!result.questions || result.questions.length === 0) return
    const formatted = result.questions
      .map((q, idx) => `${idx + 1}. [${q.priority.toUpperCase()}] ${q.question}`)
      .join('\n')

    try {
      if (!navigator.clipboard || typeof navigator.clipboard.writeText !== 'function') {
        throw new Error('Clipboard API unavailable')
      }
      await navigator.clipboard.writeText(formatted)
      setCopyStatus('copied')
      setTimeout(() => setCopyStatus('idle'), 2500)
    } catch {
      setCopyStatus('failed')
      setTimeout(() => setCopyStatus('idle'), 3500)
    }
  }

  return (
    <div className="dashboard-shell">
      <div className="mobile-nav-bar">
        <button
          type="button"
          className="secondary-button mobile-nav-toggle"
          onClick={() => setMobileNavOpen((prev) => !prev)}
          aria-expanded={mobileNavOpen}
        >
          {mobileNavOpen ? 'Close Menu' : `Section: ${navItems.find((n) => n.id === activeSection)?.label}`}
        </button>
      </div>

      <aside className={`dashboard-sidebar ${mobileNavOpen ? 'sidebar-open' : ''}`} aria-label="Analysis sections">
        <nav className="sidebar-nav">
          {navItems.map((item) => {
            const Icon = item.icon
            const isActive = activeSection === item.id
            return (
              <button
                key={item.id}
                type="button"
                className={`sidebar-item ${isActive ? 'sidebar-item-active' : ''}`}
                onClick={() => handleSelectSection(item.id)}
                aria-current={isActive ? 'page' : undefined}
              >
                <span className="sidebar-item-left">
                  <Icon />
                  <span>{item.label}</span>
                </span>
                {typeof item.count === 'number' && (
                  <span className="sidebar-count">{item.count}</span>
                )}
              </button>
            )
          })}
        </nav>
      </aside>

      <main className="dashboard-main">
        <div className="dashboard-header">
          <div>
            <div className="dashboard-status-row">
              <span className="status-pill">Analysis Complete</span>
              <span className="domain-pill">
                {result.domain.label} · {confidencePct}% confidence
              </span>
            </div>
            <h2 className="dashboard-title">Project Analysis</h2>
          </div>
          <button type="button" className="secondary-button" onClick={onBackToInput}>
            Edit Brief
          </button>
        </div>

        {activeSection === 'overview' && (
          <div className="section-stack">
            <div className="kpi-grid">
              <div className="kpi-card">
                <span className="kpi-label">Readiness Score</span>
                <div className="kpi-value-row">
                  <strong className="kpi-value">{result.readiness_score}</strong>
                  <span className="kpi-unit">/ 100</span>
                </div>
                <div className="progress-track" aria-hidden="true">
                  <div
                    className="progress-fill"
                    style={{ width: `${Math.max(0, Math.min(100, result.readiness_score))}%` }}
                  />
                </div>
                <span className="kpi-meta">Heuristic estimate</span>
              </div>

              <div className="kpi-card">
                <span className="kpi-label">Explicit Requirements</span>
                <strong className="kpi-value">{result.summary.requirements}</strong>
                <span className="kpi-meta">{result.hidden_requirements.length} hidden inferred</span>
              </div>

              <div className="kpi-card">
                <span className="kpi-label">Missing Information</span>
                <strong className="kpi-value">{result.summary.missing}</strong>
                <span className="kpi-meta">{result.summary.ambiguities} ambiguities</span>
              </div>

              <div className="kpi-card">
                <span className="kpi-label">Technical Risks</span>
                <strong className={`kpi-value ${highRisks.length > 0 ? 'kpi-danger' : ''}`}>
                  {result.risks.length}
                </strong>
                <span className="kpi-meta">{highRisks.length} high severity</span>
              </div>
            </div>

            <div className="overview-two-col">
              <section className="dash-card">
                <div className="dash-card-header">
                  <h3 className="dash-card-title">High-Priority Risks</h3>
                  <button type="button" className="link-button" onClick={() => handleSelectSection('risks')}>
                    View all
                  </button>
                </div>
                {highRisks.length === 0 ? (
                  <p className="empty-section">No high-severity risks flagged.</p>
                ) : (
                  <ul className="compact-list">
                    {highRisks.slice(0, 4).map((risk, idx) => (
                      <li key={`${risk.title}-${idx}`} className="compact-item compact-item-risk">
                        <strong>{risk.title}</strong>
                        <p>{risk.reason}</p>
                      </li>
                    ))}
                  </ul>
                )}
              </section>

              <section className="dash-card">
                <div className="dash-card-header">
                  <h3 className="dash-card-title">High-Impact Ambiguities</h3>
                  <button type="button" className="link-button" onClick={() => handleSelectSection('ambiguities')}>
                    Inspect text
                  </button>
                </div>
                {highAmbiguities.length === 0 ? (
                  <p className="empty-section">No high-impact ambiguities detected.</p>
                ) : (
                  <ul className="compact-list">
                    {highAmbiguities.slice(0, 4).map((amb, idx) => (
                      <li key={`${amb.phrase}-${idx}`} className="compact-item">
                        <span className="inline-highlight">&ldquo;{amb.phrase}&rdquo;</span>
                        <p>{amb.reason}</p>
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </div>
          </div>
        )}

        {activeSection === 'requirements' && (
          <section className="dash-card">
            <div className="dash-card-header">
              <h3 className="dash-card-title">Explicit Requirements ({result.requirements.length})</h3>
            </div>
            {result.requirements.length === 0 ? (
              <p className="empty-section">No explicit requirements detected.</p>
            ) : (
              <div className="table-wrap">
                <table className="req-table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Requirement</th>
                      <th>Category</th>
                      <th>Evidence</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.requirements.map((req) => (
                      <tr key={req.id}>
                        <td className="req-id-cell">{req.id}</td>
                        <td className="req-text-cell">{req.text}</td>
                        <td>
                          <span className="tag tag-neutral">{req.type}</span>
                        </td>
                        <td className="req-evidence-cell">&ldquo;{req.evidence}&rdquo;</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        )}

        {activeSection === 'hidden' && (
          <section className="dash-card">
            <div className="dash-card-header">
              <div>
                <h3 className="dash-card-title">Inferred Hidden Requirements ({result.hidden_requirements.length})</h3>
                <p className="dash-card-sub">
                  Suggested based on common feature dependencies — confirm with the client rather than treating as mandatory.
                </p>
              </div>
            </div>
            {hiddenGroups.length === 0 ? (
              <p className="empty-section">No hidden requirements inferred.</p>
            ) : (
              <div className="hidden-groups">
                {hiddenGroups.map(([trigger, items]) => (
                  <div key={trigger} className="hidden-group-card">
                    <div className="hidden-group-title">Triggered by: {trigger}</div>
                    <ul className="hidden-group-list">
                      {items.map((text) => (
                        <li key={text}>{text}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {activeSection === 'missing' && (
          <section className="dash-card">
            <div className="dash-card-header">
              <h3 className="dash-card-title">Missing Information ({result.missing.length})</h3>
            </div>
            {result.missing.length === 0 ? (
              <p className="empty-section">All checklist topics have concrete details.</p>
            ) : (
              <ul className="item-list">
                {result.missing.map((item) => (
                  <li key={item.topic} className="item-row">
                    <div className="item-top">
                      <span className="item-text">{item.label}</span>
                      <span className={`tag tag-severity-${item.severity}`}>{item.severity}</span>
                    </div>
                    <p className="item-sub">{item.why}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {activeSection === 'ambiguities' && (
          <div className="ambiguities-two-col">
            <section className="dash-card">
              <div className="dash-card-header">
                <div>
                  <h3 className="dash-card-title">Marked-Up Description ({result.ambiguities.length})</h3>
                  <p className="dash-card-sub">
                    {result.ambiguities.length > 0
                      ? 'Select any highlighted phrase to inspect its impact and measurable alternative.'
                      : 'No ambiguous phrases were detected.'}
                  </p>
                </div>
              </div>
              <p className="marked-up-text">
                {segments.map((seg) => {
                  if (seg.type === 'text') {
                    return <span key={seg.key}>{seg.content}</span>
                  }
                  const isSelected =
                    selectedAmbiguity &&
                    selectedAmbiguity.start === seg.ambiguity.start &&
                    selectedAmbiguity.end === seg.ambiguity.end
                  return (
                    <button
                      key={seg.key}
                      type="button"
                      className={`ambiguity-mark ${isSelected ? 'ambiguity-mark-selected' : ''}`}
                      onClick={() => onSelectAmbiguity(seg.ambiguity)}
                      aria-pressed={Boolean(isSelected)}
                      aria-label={`Ambiguous phrase: ${seg.content}. Select for details.`}
                    >
                      {seg.content}
                    </button>
                  )
                })}
              </p>
            </section>

            <section className="dash-card">
              <h3 className="dash-card-title">Ambiguity Details</h3>
              {selectedAmbiguity ? (
                <div className="ambiguity-detail" role="region" aria-label="Selected ambiguity details">
                  <div className="ambiguity-detail-header">
                    <strong>&ldquo;{selectedAmbiguity.phrase}&rdquo;</strong>
                    {selectedAmbiguity.impact && (
                      <span className={`tag tag-severity-${selectedAmbiguity.impact}`}>
                        {selectedAmbiguity.impact} impact
                      </span>
                    )}
                  </div>
                  <p className="ambiguity-detail-row">
                    <strong>Why it is vague:</strong> {selectedAmbiguity.reason}
                  </p>
                  <p className="ambiguity-detail-row">
                    <strong>Measurable example:</strong> {selectedAmbiguity.measurable_example}
                  </p>
                </div>
              ) : (
                <p className="empty-section">Select a highlighted phrase to view details.</p>
              )}
            </section>
          </div>
        )}

        {activeSection === 'risks' && (
          <section className="dash-card">
            <div className="dash-card-header">
              <h3 className="dash-card-title">Technical Risks ({result.risks.length})</h3>
            </div>
            {result.risks.length === 0 ? (
              <p className="empty-section">No specific technical risks flagged.</p>
            ) : (
              <ul className="item-list">
                {result.risks.map((risk, idx) => (
                  <li
                    key={`${risk.title}-${idx}`}
                    className={`item-row ${risk.level === 'high' ? 'item-row-high-risk' : ''}`}
                  >
                    <div className="item-top">
                      <span className="item-text">{risk.title}</span>
                      <span className={`tag tag-severity-${risk.level}`}>{risk.level}</span>
                    </div>
                    <p className="item-sub">{risk.reason}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {activeSection === 'questions' && (
          <section className="dash-card">
            <div className="dash-card-header">
              <h3 className="dash-card-title">Questions to Ask the Client ({result.questions.length})</h3>
              <div className="questions-toolbar">
                {copyStatus === 'copied' && (
                  <span className="copy-feedback copy-ok" role="status">
                    Copied {result.questions.length} questions
                  </span>
                )}
                {copyStatus === 'failed' && (
                  <span className="copy-feedback copy-err" role="alert">
                    Clipboard unavailable
                  </span>
                )}
                <button
                  type="button"
                  className="primary-button"
                  onClick={handleCopyQuestions}
                  disabled={result.questions.length === 0}
                >
                  Copy Questions
                </button>
              </div>
            </div>
            {result.questions.length === 0 ? (
              <p className="empty-section">No follow-up questions generated.</p>
            ) : (
              <ol className="question-list">
                {result.questions.map((q, idx) => (
                  <li key={`${q.topic}-${idx}`} className="question-row">
                    <div className="item-top">
                      <span className={`tag tag-severity-${q.priority}`}>{q.priority}</span>
                      <span className="question-topic">{q.topic}</span>
                    </div>
                    <p className="question-text">{q.question}</p>
                  </li>
                ))}
              </ol>
            )}
          </section>
        )}
      </main>
    </div>
  )
}
