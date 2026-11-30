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

export async function api(path, { method = 'GET', body } = {}) {
  const res = await fetch(`/api/v1${path}`, {
    method,
    credentials: 'same-origin',
    headers: {
      'Content-Type': 'application/json',
      ...(method !== 'GET' && { 'X-CSRFToken': csrfToken() }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (res.status === 204) return null
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new ApiError(res.status, data)
  return data
}

export function formatMoney(value, currency = 'TRY') {
  return new Intl.NumberFormat('tr-TR', { style: 'currency', currency }).format(Number(value))
}

export function errorText(err) {
  if (err?.status === 429) return 'Çok fazla deneme yaptın, biraz bekleyip tekrar dene.'
  return err?.message || 'Bir şeyler ters gitti.'
}
