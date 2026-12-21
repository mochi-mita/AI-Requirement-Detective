const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, { status = null, kind = 'unexpected' } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.kind = kind
  }
}

async function parseJsonSafe(response) {
  try {
    return await response.json()
  } catch {
    return null
  }
}

export async function checkHealth() {
  let response
  try {
    response = await fetch(`${API_BASE_URL}/api/health`)
  } catch {
    throw new ApiError('Unable to reach the analysis server. Please check that the backend is running.', {
      kind: 'network',
    })
  }

  const data = await parseJsonSafe(response)
  if (!response.ok || !data || typeof data.status !== 'string') {
    throw new ApiError('The analysis server returned an unexpected health response.', {
      status: response.status,
      kind: 'server',
    })
  }
  return data
}

export async function analyzeDescription(description) {
  let response
  try {
    response = await fetch(`${API_BASE_URL}/api/analyze`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ description }),
    })
  } catch {
    throw new ApiError('Unable to connect to the analysis server. Make sure FastAPI is running.', {
      kind: 'network',
    })
  }

  const data = await parseJsonSafe(response)

  if (!response.ok) {
    if (response.status === 422) {
      const detail =
        Array.isArray(data?.detail) && data.detail[0]?.msg
          ? data.detail[0].msg
          : typeof data?.detail === 'string'
            ? data.detail
            : 'Description must be between 20 and 5,000 characters.'
      throw new ApiError(detail, { status: 422, kind: 'validation' })
    }

    if (response.status === 503) {
      throw new ApiError(
        data?.detail || 'The local analysis model is currently unavailable. Please try again shortly.',
        { status: 503, kind: 'model_unavailable' },
      )
    }

    throw new ApiError('An unexpected server error occurred while analyzing the description.', {
      status: response.status,
      kind: 'server',
    })
  }

  if (
    !data ||
    typeof data !== 'object' ||
    !data.domain ||
    !Array.isArray(data.requirements) ||
    !Array.isArray(data.hidden_requirements) ||
    !Array.isArray(data.missing) ||
    !Array.isArray(data.ambiguities) ||
    !Array.isArray(data.risks) ||
    !Array.isArray(data.questions) ||
    typeof data.readiness_score !== 'number' ||
    !data.summary
  ) {
    throw new ApiError('The server returned an invalid analysis response format.', {
      status: response.status,
      kind: 'invalid_response',
    })
  }

  return data
}
