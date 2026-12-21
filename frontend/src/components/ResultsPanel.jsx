import { useState } from 'react'
import AnalysisCard from './AnalysisCard.jsx'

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
    if (amb.start < cursor) {
      continue
    }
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

export default function ResultsPanel({
  result,
  analyzedText,
  loading,
  error,
  onRetry,
  selectedAmbiguity,
  onSelectAmbiguity,
}) {
  const [copyStatus, setCopyStatus] = useState('idle')

  const handleCopyQuestions = async (questions) => {
    if (!questions || questions.length === 0) return
    const formatted = questions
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

  if (loading) {
    return (
      <section className="panel results-panel" aria-labelledby="results-heading" aria-busy="true">
        <div className="panel-header">
          <h2 id="results-heading" className="panel-title">
            Case File Analysis
          </h2>
        </div>
        <div className="state-box loading-state" role="status" aria-live="polite">
          <div className="spinner" aria-hidden="true" />
          <p className="state-title">Examining project description...</p>
          <p className="state-desc">
            Running zero-shot classification and rule-based requirement checks. The first analysis
            can take longer while the local model initializes.
          </p>
        </div>
      </section>
    )
  }

  if (error) {
    const errorTitle =
      error.kind === 'network'
        ? 'Backend server unavailable'
        : error.kind === 'model_unavailable'
          ? 'Analysis model unavailable'
          : error.kind === 'validation'
            ? 'Invalid project description'
            : 'Analysis failed'

    return (
      <section className="panel results-panel" aria-labelledby="results-heading">
        <div className="panel-header">
          <h2 id="results-heading" className="panel-title">
            Case File Analysis
          </h2>
        </div>
        <div className="state-box error-state" role="alert">
          <h3 className="error-title">{errorTitle}</h3>
          <p className="state-desc">{error.message}</p>
          {onRetry && (
            <button type="button" className="primary-button" onClick={onRetry}>
              Retry Analysis
            </button>
          )}
        </div>
      </section>
    )
  }

  if (!result) {
    return (
      <section className="panel results-panel" aria-labelledby="results-heading">
        <div className="panel-header">
          <h2 id="results-heading" className="panel-title">
            Case File Analysis
          </h2>
        </div>
        <div className="empty-state">
          <p className="empty-state-lead">
            Analysis results will appear here once you submit a project description.
          </p>
          <ul className="empty-state-list">
            <li>Detected project domain and heuristic readiness score</li>
            <li>Explicit requirements and inferred hidden requirements</li>
            <li>Interactive marked-up text highlighting ambiguous phrases</li>
            <li>Missing information, technical risks, and prioritised client questions</li>
          </ul>
        </div>
      </section>
    )
  }

  const segments = buildHighlightedSegments(analyzedText, result.ambiguities)
  const confidencePct = Math.round((result.domain?.confidence ?? 0) * 100)

  return (
    <section className="panel results-panel" aria-labelledby="results-heading">
      <div className="panel-header">
        <h2 id="results-heading" className="panel-title">
          Case File Analysis
        </h2>
      </div>

      <div className="results-stack">
        {/* A. Project Overview */}
        <div className="overview-grid">
          <div className="overview-card">
            <span className="overview-label">Detected Domain</span>
            <strong className="overview-value domain-value">{result.domain.label}</strong>
            <span className="overview-meta">{confidencePct}% confidence</span>
          </div>
          <div className="overview-card">
            <span className="overview-label">Readiness Score</span>
            <strong className="overview-value score-value">{result.readiness_score} / 100</strong>
            <span className="overview-meta">Heuristic estimate</span>
          </div>
        </div>

        {/* B. Summary Metrics */}
        <div className="summary-grid" aria-label="Analysis summary counts">
          <div className="metric-box">
            <span className="metric-number">{result.summary.requirements}</span>
            <span className="metric-label">Requirements</span>
          </div>
          <div className="metric-box">
            <span className="metric-number">{result.summary.missing}</span>
            <span className="metric-label">Missing Topics</span>
          </div>
          <div className="metric-box">
            <span className="metric-number">{result.summary.ambiguities}</span>
            <span className="metric-label">Ambiguities</span>
          </div>
          <div className="metric-box">
            <span className="metric-number">{result.summary.questions}</span>
            <span className="metric-label">Questions</span>
          </div>
        </div>

        {/* C. Marked-up Description (Signature Feature) */}
        <AnalysisCard
          title="Marked-Up Project Description"
          description={
            result.ambiguities.length > 0
              ? 'Select any highlighted phrase to inspect why it is vague and how to make it measurable.'
              : 'No ambiguous phrases were detected in this description.'
          }
          count={result.ambiguities.length}
        >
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

          {selectedAmbiguity && (
            <div className="ambiguity-detail" role="region" aria-label="Selected ambiguity details">
              <div className="ambiguity-detail-header">
                <span className="ambiguity-badge">Selected phrase</span>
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
          )}
        </AnalysisCard>

        {/* D. Explicit Requirements */}
        <AnalysisCard title="Explicit Requirements" count={result.requirements.length}>
          {result.requirements.length === 0 ? (
            <p className="empty-section">No explicit requirements detected.</p>
          ) : (
            <ul className="item-list">
              {result.requirements.map((req) => (
                <li key={req.id} className="item-row">
                  <div className="item-top">
                    <span className="item-id">{req.id}</span>
                    <span className="item-text">{req.text}</span>
                    <span className="tag tag-neutral">{req.type}</span>
                  </div>
                  <p className="item-sub">Evidence: &ldquo;{req.evidence}&rdquo;</p>
                </li>
              ))}
            </ul>
          )}
        </AnalysisCard>

        {/* E. Hidden Requirements */}
        <AnalysisCard title="Inferred Hidden Requirements" count={result.hidden_requirements.length}>
          {result.hidden_requirements.length === 0 ? (
            <p className="empty-section">No hidden requirements inferred.</p>
          ) : (
            <ul className="item-list">
              {result.hidden_requirements.map((item, idx) => (
                <li key={`${item.text}-${idx}`} className="item-row">
                  <div className="item-top">
                    <span className="item-text">{item.text}</span>
                    <span className="tag tag-accent">Because: {item.because}</span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </AnalysisCard>

        {/* F. Missing Information */}
        <AnalysisCard title="Missing Information" count={result.missing.length}>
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
        </AnalysisCard>

        {/* G. Technical Risks */}
        <AnalysisCard title="Technical Risks" count={result.risks.length}>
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
        </AnalysisCard>

        {/* H. Prioritised Questions */}
        <AnalysisCard title="Questions to Ask the Client" count={result.questions.length}>
          <div className="questions-toolbar">
            <button
              type="button"
              className="secondary-button"
              onClick={() => handleCopyQuestions(result.questions)}
              disabled={result.questions.length === 0}
            >
              Copy Questions
            </button>
            {copyStatus === 'copied' && (
              <span className="copy-feedback copy-ok" role="status">
                Copied {result.questions.length} questions to clipboard.
              </span>
            )}
            {copyStatus === 'failed' && (
              <span className="copy-feedback copy-err" role="alert">
                Could not access clipboard. Please copy manually.
              </span>
            )}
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
        </AnalysisCard>
      </div>
    </section>
  )
}
