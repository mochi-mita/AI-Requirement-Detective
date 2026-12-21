const MIN_LENGTH = 20
const MAX_LENGTH = 5000

const EXAMPLE_DESCRIPTION =
  'We need a website where people can register, submit complaints and track their applications. It should be fast, secure and support a large number of users.'

export default function InputPanel({
  description,
  onChange,
  onAnalyze,
  onClear,
  loading,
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
    <section className="panel input-panel" aria-labelledby="input-heading">
      <div className="panel-header">
        <h2 id="input-heading" className="panel-title">
          Investigate a project brief
        </h2>
        <p className="panel-subtitle">
          Paste a client description or specification to inspect it for gaps, vague terms, and implied features.
        </p>
      </div>

      <form onSubmit={handleSubmit} className="input-form" noValidate>
        <label htmlFor="project-description" className="sr-only">
          Software project description
        </label>
        <textarea
          id="project-description"
          className="description-textarea"
          value={description}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Paste a client brief or software project description (20 to 5,000 characters)..."
          rows={12}
          maxLength={MAX_LENGTH}
          aria-describedby="char-counter-hint"
        />

        <div className="input-meta-row">
          <span
            id="char-counter-hint"
            className={`char-counter ${isTooShort && totalLength > 0 ? 'char-counter-warn' : ''}`}
            aria-live="polite"
          >
            {totalLength} / {MAX_LENGTH} characters
            {isTooShort ? ` (minimum ${MIN_LENGTH} characters)` : ''}
          </span>
        </div>

        <div className="input-actions">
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

          <button
            type="submit"
            className="primary-button"
            disabled={!isValid || loading}
          >
            {loading ? 'Analyzing...' : 'Analyze Description'}
          </button>
        </div>
      </form>
    </section>
  )
}
