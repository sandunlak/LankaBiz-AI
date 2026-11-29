export interface ApiRequestOptions extends Omit<RequestInit, 'headers'> {
  accessToken?: string
  headers?: HeadersInit
}

interface ProblemDetails {
  title?: string
  detail?: unknown
  code?: string
  request_id?: string
}

export class ApiError extends Error {
  public readonly status: number
  public readonly code?: string
  public readonly requestId?: string

  constructor(
    message: string,
    status: number,
    code?: string,
    requestId?: string,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.requestId = requestId
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function readProblemDetails(value: unknown): ProblemDetails {
  if (!isRecord(value)) return {}

  return {
    title: typeof value.title === 'string' ? value.title : undefined,
    detail: value.detail,
    code: typeof value.code === 'string' ? value.code : undefined,
    request_id: typeof value.request_id === 'string' ? value.request_id : undefined,
  }
}

function formatDetail(value: unknown): string | undefined {
  if (typeof value === 'string') return value
  if (!Array.isArray(value)) return undefined

  const messages = value.flatMap((entry) => {
    if (!isRecord(entry) || typeof entry.msg !== 'string') return []
    const location = Array.isArray(entry.loc)
      ? entry.loc.filter((part): part is string | number =>
          typeof part === 'string' || typeof part === 'number',
        )
      : []
    const field = location.length > 1 ? `${location.slice(1).join('.')}: ` : ''
    return [`${field}${entry.msg}`]
  })
  return messages.length > 0 ? messages.join(' ') : undefined
}

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '')

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { accessToken, headers: requestHeaders, ...requestOptions } = options
  const headers = new Headers(requestHeaders)
  headers.set('Accept', 'application/json')
  if (requestOptions.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }
  if (accessToken) {
    headers.set('Authorization', `Bearer ${accessToken}`)
  }

  const response = await fetch(
    `${apiBaseUrl}/${path.replace(/^\/+/, '')}`,
    {
      ...requestOptions,
      credentials: 'omit',
      headers,
    },
  )

  if (!response.ok) {
    let responseBody: unknown
    const responseText = await response.text()
    try {
      responseBody = responseText ? JSON.parse(responseText) : undefined
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error
    }
    const problem = readProblemDetails(responseBody)
    throw new ApiError(
      formatDetail(problem.detail) ||
        problem.title ||
        `Request failed with status ${response.status}.`,
      response.status,
      problem.code,
      problem.request_id,
    )
  }

  return (await response.json()) as T
}

export function apiGet<T>(path: string, accessToken?: string): Promise<T> {
  return apiRequest<T>(path, { method: 'GET', accessToken })
}
