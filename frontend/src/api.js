export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

function getCsrfToken() {
  const cookie = document.cookie.split('; ').find((c) => c.startsWith('csrftoken='))
  return cookie ? decodeURIComponent(cookie.slice('csrftoken='.length)) : ''
}

// Django sends {detail: "..."} or {field: ["..."]}. Show the first message.
function readError(data) {
  const first = data && (data.detail ?? Object.values(data)[0])
  const message = Array.isArray(first) ? first[0] : first
  return typeof message === 'string' ? message : 'Something went wrong. Please try again.'
}

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`/api${path}`, options)
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new ApiError("Can't reach LabReady. Check your connection.", 0)
  }
  const isJson = response.headers.get('content-type')?.includes('application/json')
  const data = isJson ? await response.json() : null
  if (!response.ok) {
    // The session may have ended. AuthProvider listens for this and checks.
    if (response.status === 403 && !path.startsWith('/auth/')) {
      window.dispatchEvent(new Event('labready:forbidden'))
    }
    throw new ApiError(readError(data), response.status)
  }
  return data
}

export function get(path, signal) {
  return request(path, { signal })
}

async function change(method, path, body) {
  if (!getCsrfToken()) await request('/auth/csrf/')
  return request(path, {
    method,
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': getCsrfToken() },
    body: JSON.stringify(body),
  })
}

export function post(path, body = {}) {
  return change('POST', path, body)
}

export function remove(path) {
  return change('DELETE', path)
}
