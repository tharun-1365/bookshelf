/**
 * The single place that talks HTTP to the backend.
 *
 * - Paths are relative ("/api/..."), so requests go to the page's own origin
 *   and the Vite dev server forwards them to FastAPI.
 * - The session cookie is httpOnly: this code never sees or stores a token.
 *   The browser attaches it automatically because the request is same-origin.
 * - Every failure becomes an ApiError, so pages handle one error type.
 */

export class ApiError extends Error {
  /** HTTP status, or 0 when the server could not be reached at all. */
  status: number
  /** Per-field messages from a 422 validation response, keyed by field name. */
  fieldErrors: Record<string, string>

  constructor(status: number, message: string, fieldErrors: Record<string, string> = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.fieldErrors = fieldErrors
  }
}

interface ValidationItem {
  loc: (string | number)[]
  msg: string
}

function isValidationList(detail: unknown): detail is ValidationItem[] {
  return (
    Array.isArray(detail) &&
    detail.every((item) => typeof item === 'object' && item !== null && 'loc' in item && 'msg' in item)
  )
}

async function toApiError(response: Response): Promise<ApiError> {
  let detail: unknown
  try {
    detail = ((await response.json()) as { detail?: unknown }).detail
  } catch {
    detail = undefined // body was empty or not JSON
  }

  // FastAPI's own errors: {"detail": "some message"}
  if (typeof detail === 'string') {
    return new ApiError(response.status, detail)
  }

  // FastAPI validation errors (422): {"detail": [{"loc": ["body","email"], "msg": "..."}]}
  if (isValidationList(detail)) {
    const fieldErrors: Record<string, string> = {}
    for (const item of detail) {
      const field = String(item.loc[item.loc.length - 1])
      fieldErrors[field] ??= item.msg
    }
    return new ApiError(response.status, 'Please check the highlighted fields.', fieldErrors)
  }

  if (response.status >= 500) {
    return new ApiError(
      response.status,
      'The server did not respond correctly. Check that the backend is running.',
    )
  }
  return new ApiError(response.status, `Request failed (${response.status}).`)
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check your connection and try again.')
  }

  if (!response.ok) {
    throw await toApiError(response)
  }
  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}

export const api = {
  get: <T>(path: string) => request<T>('GET', path),
  post: <T>(path: string, body?: unknown) => request<T>('POST', path, body),
  patch: <T>(path: string, body: unknown) => request<T>('PATCH', path, body),
  delete: (path: string) => request<void>('DELETE', path),
}
