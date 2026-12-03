import { changed } from './sync'

function csrfToken() {
  return document.cookie.match(/(?:^|; )csrftoken=([^;]+)/)?.[1] ?? ''
}

export class ApiError extends Error {
  constructor(status, data) {
    super(data?.error?.message || 'İstek başarısız oldu')
    this.status = status
    this.code = data?.error?.code
    this.fields = data?.error?.fields ?? {}
  }
}

export async function api(path, { method = 'GET', body, headers = {} } = {}) {
  const res = await fetch(`/api/v1${path}`, {
    method,
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...(method !== 'GET' && { 'X-CSRFToken': csrfToken() }),
      ...headers,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const write = method !== 'GET' && !path.startsWith('/auth') && !path.startsWith('/notifications')
  if (res.ok && write) queueMicrotask(() => changed())
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, data)
  return data
}

export function errorText(err) {
  if (err?.status === 429) return 'Çok fazla deneme yaptın, biraz bekleyip tekrar dene.'
  return err?.message || 'Bir şeyler ters gitti.'
}

// Turns a paginated "next" URL into a path for api().
export function nextPath(url) {
  if (!url) return null
  const { pathname, search } = new URL(url, location.origin)
  return pathname.replace(/^\/api\/v1/, '') + search
}

// randomUUID needs a secure context; getRandomValues does not.
export function newIdempotencyKey() {
  if (crypto.randomUUID && window.isSecureContext) return crypto.randomUUID()
  return [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, '0')).join('')
}

// Only same-app paths; blocks "//evil.com" and "/\evil.com".
export function safeNext(value) {
  return typeof value === 'string' && /^\/(?![/\\])/.test(value) ? value : null
}
