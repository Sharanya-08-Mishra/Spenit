// Centralized API configuration. All pages/hooks should call the backend via this module.
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

export class ApiError extends Error {
  constructor(status, body) {
    super(formatDetail(body?.detail) || `Request failed with status ${status}`)
    this.status = status
    this.body = body
  }
}

// FastAPI returns either a string or a list of validation errors in `detail`.
function formatDetail(detail) {
  if (!detail) return ''
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((d) => (d.msg || '').replace(/^Value error, /, ''))
      .filter(Boolean)
      .join('. ')
  }
  return ''
}

let unauthorizedHandler = null

// Lets the auth layer react to expired/invalid sessions (HTTP 401 on an authenticated call).
export function setUnauthorizedHandler(handler) {
  unauthorizedHandler = handler
}

export async function apiRequest(path, { method = 'GET', body, headers = {}, token } = {}) {
  let res
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers: {
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...headers,
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, { detail: 'Cannot reach the Spenit server. Please check your connection.' })
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) {
    if (res.status === 401 && token && unauthorizedHandler) unauthorizedHandler()
    throw new ApiError(res.status, data)
  }
  return data
}

export const api = {
  get: (path, opts) => apiRequest(path, { ...opts, method: 'GET' }),
  post: (path, body, opts) => apiRequest(path, { ...opts, method: 'POST', body }),
  put: (path, body, opts) => apiRequest(path, { ...opts, method: 'PUT', body }),
  patch: (path, body, opts) => apiRequest(path, { ...opts, method: 'PATCH', body }),
  delete: (path, opts) => apiRequest(path, { ...opts, method: 'DELETE' }),
}

export const checkHealth = () => api.get('/health')
