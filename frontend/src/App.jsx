import { useState } from 'react'
import { analyzeDescription } from './api.js'
import Header from './components/Header.jsx'
import InputPanel from './components/InputPanel.jsx'
import ResultsPanel from './components/ResultsPanel.jsx'

export default function App() {
  const [description, setDescription] = useState('')
  const [analyzedText, setAnalyzedText] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [selectedAmbiguity, setSelectedAmbiguity] = useState(null)

  const handleDescriptionChange = (nextValue) => {
    setDescription(nextValue)
    if (error) {
      setError(null)
    }
    if (result && nextValue.trim() !== analyzedText) {
      setResult(null)
      setSelectedAmbiguity(null)
    }
  }

  const handleAnalyze = async () => {
    const trimmed = description.trim()
    setLoading(true)
    setError(null)
    setSelectedAmbiguity(null)

    try {
      const data = await analyzeDescription(trimmed)
      setResult(data)
      setAnalyzedText(trimmed)
      if (data.ambiguities.length > 0) {
        setSelectedAmbiguity(data.ambiguities[0])
      }
    } catch (err) {
      setResult(null)
      setError({
        message: err.message || 'An unexpected error occurred.',
        kind: err.kind || 'unexpected',
      })
    } finally {
      setLoading(false)
    }
  }

  const handleClear = () => {
    setDescription('')
    setAnalyzedText('')
    setResult(null)
    setError(null)
    setSelectedAmbiguity(null)
  }

  return (
    <div className="app-shell">
      <Header />
      <main className="main-layout">
        <InputPanel
          description={description}
          onChange={handleDescriptionChange}
          onAnalyze={handleAnalyze}
          onClear={handleClear}
          loading={loading}
        />
        <ResultsPanel
          result={result}
          analyzedText={analyzedText}
          loading={loading}
          error={error}
          onRetry={handleAnalyze}
          selectedAmbiguity={selectedAmbiguity}
          onSelectAmbiguity={setSelectedAmbiguity}
        />
      </main>
    </div>
  )
}
