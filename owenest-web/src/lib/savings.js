import { BadgeDollarSign, ChartCandlestick, Coins, Gem, Layers, Package } from '@lucide/vue'

export const kinds = [
  { value: 'fx', label: 'Döviz', icon: BadgeDollarSign, unit: '' },
  { value: 'gold', label: 'Altın', icon: Coins, unit: 'adet' },
  { value: 'silver', label: 'Gümüş', icon: Gem, unit: 'gr' },
  { value: 'stock', label: 'Hisse', icon: ChartCandlestick, unit: 'lot' },
  { value: 'fund', label: 'Fon', icon: Layers, unit: 'pay' },
  { value: 'other', label: 'Diğer', icon: Package, unit: 'adet' },
]
export const kindMap = Object.fromEntries(kinds.map((k) => [k.value, k]))

export const catalog = {
  fx: [
    { value: 'USD', label: 'ABD doları' },
    { value: 'EUR', label: 'Euro' },
    { value: 'GBP', label: 'Sterlin' },
  ],
  gold: [
    { value: 'gram', label: 'Gram altın' },
    { value: 'ceyrek', label: 'Çeyrek altın' },
    { value: 'yarim', label: 'Yarım altın' },
    { value: 'tam', label: 'Tam altın' },
    { value: 'cumhuriyet', label: 'Cumhuriyet altını' },
  ],
  silver: [{ value: 'gram', label: 'Gram gümüş' }],
}

// "50 lot", "1.000 USD", "12,5 gr"
export function unitOf(asset) {
  if (asset.kind === 'fx') return asset.code
  if (asset.kind === 'gold' && asset.code === 'gram') return 'gr'
  return kindMap[asset.kind]?.unit ?? ''
}

export function formatQuantity(value) {
  return Number(value).toLocaleString('tr-TR', { maximumFractionDigits: 6 })
}

// Decimal string for an input: "28.5000" -> "28,5"
export function toInput(value) {
  if (value === null || value === undefined || value === '') return ''
  return String(Number(value)).replace('.', ',')
}
