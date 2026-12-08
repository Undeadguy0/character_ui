/**
 * Base HTTP client: JSON fetch helpers, user-safe error mapping.
 * Does not handle or expose provider secrets.
 */

/** Base URL from Vite env; empty string = same-origin / Vite proxy. */
const API_BASE_URL =
  ((import.meta as ImportMeta & { env: Record<string, string | undefined> }).env
    .VITE_API_URL) ?? ''

const DEFAULT_ERROR_MESSAGE = 'Не удалось выполнить запрос. Попробуйте ещё раз.'
const NETWORK_ERROR_MESSAGE = 'Нет соединения с сервером. Проверьте сеть и попробуйте ещё раз.'
const PARSE_ERROR_MESSAGE = 'Получен некорректный ответ сервера.'

export interface ApiErrorBody {
  code: string
  message: string
}

export class ApiError extends Error {
  readonly code: string
  readonly status: number

  constructor(code: string, message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

export function getApiBaseUrl(): string {
  return API_BASE_URL
}

/** Build absolute request URL from a path (or pass through absolute URLs). */
export function apiUrl(path: string): string {
  if (/^https?:\/\//i.test(path)) {
    return path
  }
  const base = API_BASE_URL.replace(/\/$/, '')
  const normalized = path.startsWith('/') ? path : `/${path}`
  return `${base}${normalized}`
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

function extractErrorBody(payload: unknown): ApiErrorBody | null {
  if (!isRecord(payload)) {
    return null
  }
  const error = payload.error
  if (!isRecord(error)) {
    return null
  }
  const code = error.code
  const message = error.message
  if (typeof code !== 'string' || typeof message !== 'string') {
    return null
  }
  // Only forward code + user-safe message; never attach raw provider payloads.
  return { code, message }
}

async function mapResponseError(response: Response): Promise<ApiError> {
  let payload: unknown
  try {
    payload = await response.json()
  } catch {
    return new ApiError('http_error', DEFAULT_ERROR_MESSAGE, response.status)
  }

  const body = extractErrorBody(payload)
  if (body) {
    return new ApiError(body.code, body.message, response.status)
  }

  return new ApiError('http_error', DEFAULT_ERROR_MESSAGE, response.status)
}

export type ApiRequestOptions = Omit<RequestInit, 'body'> & {
  body?: unknown
  /** When true, skip JSON parse and return undefined (e.g. empty 204). */
  emptyResponse?: boolean
}

/**
 * Typed fetch wrapper: JSON body/response, user-safe ApiError on failure.
 */
export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { body, emptyResponse = false, headers, ...init } = options

  const requestHeaders = new Headers(headers)
  if (body !== undefined && !requestHeaders.has('Content-Type')) {
    requestHeaders.set('Content-Type', 'application/json')
  }
  if (!requestHeaders.has('Accept')) {
    requestHeaders.set('Accept', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(apiUrl(path), {
      ...init,
      headers: requestHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError('network_error', NETWORK_ERROR_MESSAGE, 0)
  }

  if (!response.ok) {
    throw await mapResponseError(response)
  }

  if (emptyResponse || response.status === 204) {
    return undefined as T
  }

  const text = await response.text()
  if (!text) {
    return undefined as T
  }

  try {
    return JSON.parse(text) as T
  } catch {
    throw new ApiError('parse_error', PARSE_ERROR_MESSAGE, response.status)
  }
}

export function apiGet<T>(path: string, init?: Omit<ApiRequestOptions, 'method' | 'body'>): Promise<T> {
  return apiRequest<T>(path, { ...init, method: 'GET' })
}

export function apiPost<T>(
  path: string,
  body?: unknown,
  init?: Omit<ApiRequestOptions, 'method' | 'body'>,
): Promise<T> {
  return apiRequest<T>(path, { ...init, method: 'POST', body })
}
