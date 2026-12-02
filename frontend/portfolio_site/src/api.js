const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')

/** Backend origin, for turning `/media/...` paths into full image URLs. */
export const BACKEND_ORIGIN = new URL(API_URL, window.location.origin).origin

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

const flatten = (value) => {
  if (Array.isArray(value)) return value.map(flatten).join(' ')
  if (value && typeof value === 'object') return Object.values(value).map(flatten).join(' ')
  return String(value)
}

/**
 * Call the backend.
 * - body: plain object (sent as JSON) or FormData (sent as multipart)
 * - responseType: 'json' (default), 'text' or 'blob'
 */
export async function request(path, { method = 'GET', body, token, responseType = 'json' } = {}) {
  const isForm = body instanceof FormData
  let res
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      headers: {
        ...(body && !isForm ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
    })
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running, then try again.", 0)
  }

  if (res.ok) {
    if (res.status === 204) return null
    if (responseType === 'text') return res.text()
    if (responseType === 'blob') return res.blob()
    return res.json().catch(() => ({}))
  }

  const data = await res.json().catch(() => ({}))
  const fields = {}
  for (const [key, value] of Object.entries(data)) {
    if (key !== 'detail' && key !== 'code' && key !== 'messages') fields[key] = flatten(value)
  }
  let message = data.detail ? flatten(data.detail) : ''
  if (fields.non_field_errors) {
    message = fields.non_field_errors
    delete fields.non_field_errors
  }
  if (res.status === 429) {
    message = message.includes('throttled')
      ? `Too many requests. ${message.replace(/^Request was throttled\.\s*/, '')}`
      : 'Too many attempts. Wait a minute, then try again.'
  }
  if (!message) {
    const firstField = Object.values(fields)[0]
    message = firstField || `The server returned an error (${res.status}). Try again.`
  }
  throw new ApiError(message, res.status, fields)
}
