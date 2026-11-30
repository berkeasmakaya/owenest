const moneyFormatters = new Map()

export function formatMoney(value, currency = 'TRY', { sign = false } = {}) {
  const key = `${currency}:${sign}`
  if (!moneyFormatters.has(key)) {
    moneyFormatters.set(
      key,
      new Intl.NumberFormat('tr-TR', { style: 'currency', currency, signDisplay: sign ? 'exceptZero' : 'auto' }),
    )
  }
  return moneyFormatters.get(key).format(Number(value))
}

// Accepts "1.250,40", "1250,4" or "1250.40"; returns "1250.40" or null.
export function parseAmount(input) {
  const raw = String(input ?? '').replace(/\s|₺/g, '')
  if (!raw) return null
  const lastComma = raw.lastIndexOf(',')
  const lastDot = raw.lastIndexOf('.')
  let normalized = raw
  if (lastComma > lastDot) normalized = raw.replace(/\./g, '').replace(',', '.')
  else if (lastDot > lastComma && raw.split('.').length > 2) normalized = raw.replace(/\.(?=.*\.)/g, '')
  else normalized = raw.replace(/,/g, '')
  if (!/^\d+(\.\d{1,2})?$/.test(normalized)) return null
  const value = Number(normalized)
  return value > 0 ? value.toFixed(2) : null
}

export function formatDate(iso, opts = { day: 'numeric', month: 'short' }) {
  return new Intl.DateTimeFormat('tr-TR', opts).format(new Date(iso))
}

export function initials(name = '') {
  return name.trim().split(/\s+/).slice(0, 2).map((p) => p[0]?.toLocaleUpperCase('tr-TR') ?? '').join('') || '?'
}

export function formatIban(iban = '') {
  return iban.replace(/\s/g, '').replace(/(.{4})/g, '$1 ').trim()
}

// ISO 13616 mod-97, mirrors the backend check.
export function isValidIban(value) {
  const iban = value.replace(/\s/g, '').toUpperCase()
  if (!/^[A-Z]{2}\d{2}[A-Z0-9]{11,30}$/.test(iban)) return false
  if (iban.startsWith('TR') && iban.length !== 26) return false
  const digits = (iban.slice(4) + iban.slice(0, 4)).replace(/[A-Z]/g, (c) => c.charCodeAt(0) - 55)
  let rest = 0
  for (const d of digits) rest = (rest * 10 + Number(d)) % 97
  return rest === 1
}
