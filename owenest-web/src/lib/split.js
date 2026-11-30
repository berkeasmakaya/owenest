// Mirrors backend allocation.py so previews match saved shares.
import { parseAmount } from './format.js'

export const toCents = (text) => {
  const value = parseAmount(text)
  return value === null ? null : Math.round(Number(value) * 100)
}

export const centsToText = (cents) => (cents / 100).toFixed(2)

function gcd(a, b) {
  while (b) [a, b] = [b, a % b]
  return a
}

// weights: { id: [numerator BigInt, denominator BigInt] }
function allocateRational(total, weights) {
  const ids = Object.keys(weights).map(Number).filter((id) => weights[id][0] > 0n)
  if (!ids.length) return null
  const den = ids.reduce((acc, id) => (acc * weights[id][1]) / gcd(acc, weights[id][1]), 1n)
  const scaled = Object.fromEntries(ids.map((id) => [id, (weights[id][0] * den) / weights[id][1]]))
  const sum = ids.reduce((s, id) => s + scaled[id], 0n)
  const T = BigInt(total)
  const result = {}
  const rem = {}
  for (const id of ids) {
    result[id] = (T * scaled[id]) / sum
    rem[id] = (T * scaled[id]) % sum
  }
  let leftover = T - ids.reduce((s, id) => s + result[id], 0n)
  const order = [...ids].sort((a, b) => (rem[b] > rem[a] ? 1 : rem[b] < rem[a] ? -1 : a - b))
  for (const id of order) {
    if (leftover <= 0n) break
    result[id] += 1n
    leftover -= 1n
  }
  return Object.fromEntries(ids.map((id) => [id, Number(result[id])]))
}

// "12,5" -> [125n, 10n]
function decimalToRational(text) {
  const raw = String(text ?? '').trim().replace(',', '.')
  if (!/^\d+(\.\d{1,4})?$/.test(raw)) return null
  const [int, frac = ''] = raw.split('.')
  return [BigInt(int + frac), 10n ** BigInt(frac.length)]
}

export function allocate(total, weights) {
  return allocateRational(total, Object.fromEntries(Object.entries(weights).map(([k, w]) => [k, [BigInt(w), 1n]])))
}

/**
 * Returns { total, shares: {id: cents}, error } for the composer state.
 */
export function previewSplit(state) {
  const { method } = state
  if (method === 'itemized') {
    if (!state.items.length) return { error: 'En az bir kalem ekle.' }
    const weights = {}
    let total = 0
    for (const item of state.items) {
      const cents = toCents(item.amount)
      if (cents === null) return { error: 'Her kalemin tutarını gir.' }
      if (!item.participants.length) return { error: 'Her kalemde en az bir kişi seç.' }
      total += cents
      const n = BigInt(item.participants.length)
      for (const id of item.participants) {
        const [num, den] = weights[id] ?? [0n, 1n]
        weights[id] = [num * n + BigInt(cents) * den, den * n]
      }
    }
    return { total, shares: allocateRational(total, weights) }
  }

  const total = toCents(state.amount)
  if (total === null) return { error: 'Tutarı gir.' }

  if (method === 'equal') {
    if (!state.participants.length) return { total, error: 'En az bir kişi seç.' }
    return { total, shares: allocate(total, Object.fromEntries(state.participants.map((id) => [id, 1]))) }
  }

  if (method === 'exact') {
    const shares = {}
    let sum = 0
    for (const [id, text] of Object.entries(state.entries)) {
      if (!String(text).trim()) continue
      const cents = toCents(text)
      if (cents === null) return { total, error: 'Tutarları kontrol et.' }
      shares[id] = cents
      sum += cents
    }
    const diff = total - sum
    if (diff) return { total, shares, remaining: diff, error: diff > 0 ? 'Dağıtılmamış tutar var.' : 'Paylar toplamı tutarı aşıyor.' }
    return { total, shares, remaining: 0 }
  }

  const weights = {}
  let sum = [0n, 1n]
  for (const [id, text] of Object.entries(state.entries)) {
    if (!String(text).trim()) continue
    const r = decimalToRational(text)
    if (!r) return { total, error: method === 'percent' ? 'Yüzdeleri kontrol et.' : 'Pay sayılarını kontrol et.' }
    weights[id] = r
    sum = [sum[0] * r[1] + r[0] * sum[1], sum[1] * r[1]]
  }
  if (method === 'percent') {
    const pct = Number(sum[0]) / Number(sum[1])
    if (Math.abs(pct - 100) > 1e-9) return { total, percentTotal: pct, error: `Yüzdelerin toplamı 100 olmalı (şu an ${pct.toLocaleString('tr-TR')}).` }
  }
  const shares = allocateRational(total, weights)
  if (!shares) return { total, error: 'En az bir kişiye pay ver.' }
  return { total, shares, percentTotal: method === 'percent' ? 100 : undefined }
}
