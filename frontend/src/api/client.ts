/**
 * Base HTTP client: JSON fetch helpers, user-safe error mapping.
 * Does not handle or expose provider secrets.
 */

import {
  FALLBACK_ERROR_MESSAGE,
  NETWORK_ERROR_MESSAGE,
  PARSE_ERROR_MESSAGE,
  parseErrorResponse,
  type ErrorObject,
} from '../types/api'

export type { ApiErrorObject, ApiErrorResponse, ErrorObject, ErrorResponse } from '../types/api'
export {
  FALLBACK_ERROR_MESSAGE,
  NETWORK_ERROR_MESSAGE,
  PARSE_ERROR_MESSAGE,
  getApiErrorMessage,
  getErrorMessage,
  isApiErrorObject,
  isApiErrorResponse,
  isErrorObject,
  isErrorResponse,
  parseApiErrorResponse,
  parseErrorResponse,
} from '../types/api'

/** Base URL from Vite env; empty string = same-origin / Vite proxy. */
const API_BASE_URL =
  ((import.meta as ImportMeta & { env: Record<string, string | undefined> }).env
    .VITE_API_URL) ?? ''

/** @deprecated Use FALLBACK_ERROR_MESSAGE from '@/types/api'. Kept for compatibility. */
export const DEFAULT_ERROR_MESSAGE = FALLBACK_ERROR_MESSAGE

/** Compatibility alias for shared error object shape. */
export type ApiErrorBody = ErrorObject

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

/**
 * Extract a user-safe Russian message from an unknown thrown value.
 * Never inspects or logs raw payloads; only known-safe ApiError messages pass through.
 */
export function getSafeErrorMessage(
  error: unknown,
  fallback: string = FALLBACK_ERROR_MESSAGE,
): string {
  if (error instanceof ApiError) {
    const message = error.message.trim()
    return message.length > 0 ? message : fallback
  }
  return fallback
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

/**
 * Safely parse a fetch Response body as an API error envelope.
 * Returns a user-safe ApiError; never logs response bodies or secrets.
 */
export async function parseApiError(response: Response): Promise<ApiError> {
  let payload: unknown
  try {
    payload = await response.json()
  } catch {
    return new ApiError('http_error', FALLBACK_ERROR_MESSAGE, response.status)
  }

  const body = parseErrorResponse(payload)
  if (body) {
    return new ApiError(body.code, body.message, response.status)
  }

  return new ApiError('http_error', FALLBACK_ERROR_MESSAGE, response.status)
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
    throw await parseApiError(response)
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

/** Compatibility alias requested by shared API helpers. */
export const requestJson = apiRequest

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
