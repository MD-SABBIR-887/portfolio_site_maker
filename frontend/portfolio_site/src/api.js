const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api').replace(/\/$/, '')

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message)
    this.status = status
    this.fields = fields
  }
}

const flatten = (value) => (Array.isArray(value) ? value.join(' ') : String(value))

export async function request(path, { method = 'GET', body, token } = {}) {
  let res
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError("Can't reach the server. Check that the backend is running, then try again.", 0)
  }

  const data = await res.json().catch(() => ({}))
  if (res.ok) return data

  const fields = {}
  for (const [key, value] of Object.entries(data)) {
    if (key !== 'detail' && key !== 'code' && key !== 'messages') fields[key] = flatten(value)
  }
  let message = data.detail ? flatten(data.detail) : ''
  if (fields.non_field_errors) {
    message = fields.non_field_errors
    delete fields.non_field_errors
  }
  if (res.status === 429) message = 'Too many attempts. Wait a minute, then try again.'
  if (!message) {
    message = Object.keys(fields).length
      ? 'Some details need fixing. See the messages below each field.'
      : `The server returned an error (${res.status}). Try again.`
  }
  throw new ApiError(message, res.status, fields)
}
