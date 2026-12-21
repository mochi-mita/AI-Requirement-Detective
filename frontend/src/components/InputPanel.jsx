import {
  AmbiguityIcon,
  HiddenIcon,
  QuestionsIcon,
  RequirementsIcon,
  RiskIcon,
} from './Icons.jsx'

const MIN_LENGTH = 20
const MAX_LENGTH = 5000

const EXAMPLE_DESCRIPTION =
  'We need an online shopping website where customers can create accounts, browse products, add items to their cart and make payments. The website should be fast, secure, modern and user-friendly. It should support a large number of customers and provide real-time order tracking. We want the application to be affordable and reliable.'

const CAPABILITIES = [
  {
    icon: RequirementsIcon,
    title: 'Requirement Extraction',
    desc: 'Separates functional features and measurable constraints.',
  },
  {
    icon: HiddenIcon,
    title: 'Hidden Requirements',
    desc: 'Surfaces implied capabilities from detected features.',
  },
  {
    icon: AmbiguityIcon,
    title: 'Ambiguity Analysis',
    desc: 'Highlights vague phrases with measurable alternatives.',
  },
  {
    icon: RiskIcon,
    title: 'Technical Risks',
    desc: 'Flags security, scale, and scope risks early.',
  },
  {
    icon: QuestionsIcon,
    title: 'Client Questions',
    desc: 'Generates prioritized discovery questions to ask.',
  },
]

export default function InputPanel({
  description,
  onChange,
  onAnalyze,
  onClear,
  loading,
  error,
}) {
  const trimmedLength = Array.from(description.trim()).length
  const totalLength = Array.from(description).length
  const isTooShort = trimmedLength < MIN_LENGTH
  const isTooLong = trimmedLength > MAX_LENGTH
  const isValid = !isTooShort && !isTooLong

  const handleSubmit = (event) => {
    event.preventDefault()
    if (!isValid || loading) return
    onAnalyze()
  }

  return (
    <div className="input-screen">
      <section className="hero-section">
        <h2 className="hero-headline">
          Turn unclear project briefs into actionable requirements.
        </h2>
        <p className="hero-subtext">
          Identify hidden requirements, expose ambiguity, uncover technical risks, and discover
          the questions that need answers before development begins.
        </p>
      </section>

      <section className="input-card" aria-labelledby="input-heading">
        <form onSubmit={handleSubmit} className="input-form" noValidate>
          <div className="input-label-row">
            <label htmlFor="project-description" id="input-heading" className="input-label">
              Project Description
            </label>
            <span
              id="char-counter-hint"
              className={`char-counter ${isTooShort && totalLength > 0 ? 'char-counter-warn' : ''}`}
              aria-live="polite"
            >
              {totalLength} / {MAX_LENGTH} characters
              {isTooShort ? ` (minimum ${MIN_LENGTH} characters)` : ''}
            </span>
          </div>

          <textarea
            id="project-description"
            className="description-textarea"
            value={description}
            onChange={(e) => onChange(e.target.value)}
            placeholder="Paste a client brief or software project description (20 to 5,000 characters)..."
            rows={8}
            maxLength={MAX_LENGTH}
            aria-describedby="char-counter-hint"
            disabled={loading}
          />

          {error && (
            <div className="inline-error" role="alert">
              <div>
                <strong>
                  {error.kind === 'network'
                    ? 'Backend server unavailable: '
                    : error.kind === 'model_unavailable'
                      ? 'Analysis model unavailable: '
                      : error.kind === 'validation'
                        ? 'Invalid description: '
                        : 'Analysis failed: '}
                </strong>
                <span>{error.message}</span>
              </div>
              <button type="button" className="secondary-button" onClick={onAnalyze} disabled={loading || !isValid}>
                Retry
              </button>
            </div>
          )}

          {loading && (
            <div className="inline-loading" role="status" aria-live="polite">
              <div className="spinner-sm" aria-hidden="true" />
              <span>
                Examining project description with zero-shot classification and rule checks. The
                first run can take longer while the local model initializes.
              </span>
            </div>
          )}

          <div className="input-actions">
            <div className="input-actions-left">
              <button
                type="button"
                className="secondary-button"
                onClick={() => onChange(EXAMPLE_DESCRIPTION)}
                disabled={loading}
              >
                Try an example
              </button>
              <button
                type="button"
                className="ghost-button"
                onClick={onClear}
                disabled={loading || totalLength === 0}
              >
                Clear
              </button>
            </div>

            <button
              type="submit"
              className="primary-button"
              disabled={!isValid || loading}
            >
              {loading ? 'Analysing Project...' : 'Analyse Project'}
            </button>
          </div>
        </form>
      </section>

      <section className="capabilities-grid" aria-label="Analysis capabilities">
        {CAPABILITIES.map((cap) => {
          const Icon = cap.icon
          return (
            <div key={cap.title} className="capability-card">
              <span className="capability-icon">
                <Icon />
              </span>
              <h3 className="capability-title">{cap.title}</h3>
              <p className="capability-desc">{cap.desc}</p>
            </div>
          )
        })}
      </section>
    </div>
  )
}
