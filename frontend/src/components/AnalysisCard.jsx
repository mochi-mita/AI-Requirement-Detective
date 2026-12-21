export default function AnalysisCard({ title, description, count, children }) {
  return (
    <article className="analysis-card">
      <div className="analysis-card-header">
        <h3 className="analysis-card-title">{title}</h3>
        {typeof count === 'number' && (
          <span className="analysis-card-count" aria-label={`${count} items`}>
            {count}
          </span>
        )}
      </div>
      {description && <p className="analysis-card-desc">{description}</p>}
      <div className="analysis-card-body">{children}</div>
    </article>
  )
}
