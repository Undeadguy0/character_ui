/**
 * Shared API types mirroring the backend ErrorResponse envelope.
 * Keep in sync with backend/app/schemas/chat.py (ErrorObject/ErrorResponse).
 *
 * Secret-bearing fields must never be represented as readable values here.
 */

/** Machine-readable error code plus a user-safe message (Russian). */
export interface ErrorObject {
  code: string
  message: string
}

/** Standard error envelope returned by the backend. */
export interface ErrorResponse {
  error: ErrorObject
}

/** Compatibility aliases (explicit API-prefixed names). */
export type ApiErrorObject = ErrorObject
export type ApiErrorResponse = ErrorResponse

/** Safe Russian fallback when an error cannot be parsed or displayed safely. */
export const FALLBACK_ERROR_MESSAGE =
  'Не удалось выполнить запрос. Попробуйте ещё раз.'

export const NETWORK_ERROR_MESSAGE =
  'Нет соединения с сервером. Проверьте сеть и попробуйте ещё раз.'

export const PARSE_ERROR_MESSAGE = 'Получен некорректный ответ сервера.'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null
}

/**
 * Type guard for the backend error object: { code: string, message: string }.
 * Accepts only the two expected fields as strings; ignores any extra fields so
 * secret-bearing payloads are never surfaced through this helper.
 */
export function isErrorObject(value: unknown): value is ErrorObject {
  if (!isRecord(value)) {
    return false
  }
  return typeof value.code === 'string' && typeof value.message === 'string'
}

/** Type guard for the backend ErrorResponse envelope: { error: ErrorObject }. */
export function isErrorResponse(value: unknown): value is ErrorResponse {
  if (!isRecord(value)) {
    return false
  }
  return isErrorObject(value.error)
}

/**
 * Safely parse an unknown payload into an ErrorObject.
 * Returns null when the payload does not match the expected envelope.
 * Never throws and never logs the payload.
 */
export function parseErrorResponse(payload: unknown): ErrorObject | null {
  if (!isErrorResponse(payload)) {
    return null
  }
  return {
    code: payload.error.code,
    message: payload.error.message,
  }
}

/** Compatibility aliases for helper names. */
export const isApiErrorObject = isErrorObject
export const isApiErrorResponse = isErrorResponse
export const parseApiErrorResponse = parseErrorResponse

/**
 * Return a user-safe Russian message from an unknown API error payload.
 * Falls back to a generic message when the payload is missing/unsafe.
 */
export function getErrorMessage(
  payload: unknown,
  fallback: string = FALLBACK_ERROR_MESSAGE,
): string {
  const parsed = parseErrorResponse(payload)
  if (!parsed) {
    return fallback
  }
  const message = parsed.message.trim()
  return message.length > 0 ? message : fallback
}

/** Compatibility alias for helper name. */
export const getApiErrorMessage = getErrorMessage
