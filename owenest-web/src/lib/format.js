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

// Accepts "1.250,40", "45.000", "1250,4" or "1250.40"; returns "1250.40" or null.
export function parseAmount(input) {
  const raw = String(input ?? '').replace(/[\s₺€$£]/g, '')
  if (!raw) return null
  let normalized
  if (raw.includes(',')) {
    // Turkish style: dots group thousands, comma is the decimal mark.
    if (!/^\d{1,3}(\.\d{3})*(,\d{1,2})?$|^\d+(,\d{1,2})?$/.test(raw)) return null
    normalized = raw.replace(/\./g, '').replace(',', '.')
  } else if (/^\d{1,3}(\.\d{3})+$/.test(raw)) {
    // "45.000" or "1.250.000": dots are thousands separators.
    normalized = raw.replace(/\./g, '')
  } else {
    if (!/^\d+(\.\d{1,2})?$/.test(raw)) return null
    normalized = raw
  }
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

// Turkish possessive suffix for a day number: 1'i, 2'si, 3'ü, 6'sı, 30'u.
export function dayWithSuffix(n) {
  const tens = { 10: "'u", 20: "'si", 30: "'u" }
  const ones = { 1: "'i", 2: "'si", 3: "'ü", 4: "'ü", 5: "'i", 6: "'sı", 7: "'si", 8: "'i", 9: "'u" }
  return `${n}${n % 10 === 0 ? tens[n] : ones[n % 10]}`
}

// Live input text: "16000,5" -> "16.000,5"; a typed "." becomes the decimal comma.
export function groupAmount(text, { decimalDot = false, decimals = 2 } = {}) {
  let raw = String(text ?? '').replace(/[^\d.,]/g, '')
  if (decimalDot && !raw.includes(',')) raw = raw.replace(new RegExp(`\\.(?=\\d{0,${decimals}}$)`), ',')
  raw = raw.replace(/\./g, '')
  const [int, ...rest] = raw.split(',')
  const grouped = int.replace(/^0+(?=\d)/, '').replace(/\B(?=(\d{3})+(?!\d))/g, '.')
  return rest.length ? `${grouped},${rest.join('').slice(0, decimals)}` : grouped
}

// Like parseAmount but for quantities and unit prices (up to 6 decimals).
export function parseQuantity(input) {
  const raw = String(input ?? '').replace(/[\s₺€$£]/g, '')
  if (!raw) return null
  const normalized = raw.includes(',') ? raw.replace(/\./g, '').replace(',', '.') : /^\d{1,3}(\.\d{3})+$/.test(raw) ? raw.replace(/\./g, '') : raw
  if (!/^\d+(\.\d{1,6})?$/.test(normalized) || Number(normalized) <= 0) return null
  return normalized
}
