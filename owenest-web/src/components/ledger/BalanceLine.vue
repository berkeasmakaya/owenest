<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { formatMoney } from '../../lib/format'

// Month-end balance; null months (before the opening balance) are skipped.
const props = defineProps({
  months: { type: Array, required: true },
  values: { type: Array, required: true },
  currency: { type: String, default: 'TRY' },
})

const box = ref(null)
const width = ref(600)
const height = 180
const pad = { top: 14, right: 12, bottom: 24, left: 52 }
let observer
onMounted(() => {
  observer = new ResizeObserver(([e]) => (width.value = Math.max(280, e.contentRect.width)))
  observer.observe(box.value)
})
onBeforeUnmount(() => observer?.disconnect())

const nums = computed(() => props.values.map((v) => (v === null ? null : Number(v))))
const present = computed(() => nums.value.filter((v) => v !== null))
function nice(v) {
  if (!v) return 0
  const step = 10 ** Math.floor(Math.log10(Math.abs(v)))
  return Math.sign(v) * Math.ceil((Math.abs(v) * 1.1) / step) * step
}
const yMax = computed(() => Math.max(1, nice(Math.max(0, ...present.value))))
const yMin = computed(() => Math.min(0, nice(Math.min(0, ...present.value))))
const plotW = computed(() => width.value - pad.left - pad.right)
const plotH = height - pad.top - pad.bottom
const x = (i) => pad.left + (props.months.length > 1 ? (i / (props.months.length - 1)) * plotW.value : plotW.value / 2)
const y = (v) => pad.top + plotH - ((v - yMin.value) / (yMax.value - yMin.value)) * plotH
const path = computed(() => {
  let d = ''
  let pen = false
  nums.value.forEach((v, i) => {
    if (v === null) return (pen = false)
    d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`
    pen = true
  })
  return d
})
const ticks = computed(() => [...new Set([yMin.value, 0, yMax.value])])
const compact = new Intl.NumberFormat('tr-TR', { notation: 'compact', maximumFractionDigits: 1 })
const short = (m) => new Intl.DateTimeFormat('tr-TR', { month: 'short' }).format(new Date(`${m}-01T12:00:00`))
const long = (m) => new Intl.DateTimeFormat('tr-TR', { month: 'long', year: 'numeric' }).format(new Date(`${m}-01T12:00:00`))
const money = (v) => formatMoney(v, props.currency)
const last = computed(() => props.months.length - 1)
const every = computed(() => (width.value < 420 ? 2 : 1))

const active = ref(null)
function onMove(e) {
  const rect = e.currentTarget.getBoundingClientRect()
  const px = ((e.clientX - rect.left) / rect.width) * width.value
  const i = Math.round(((px - pad.left) / plotW.value) * last.value)
  active.value = Math.min(Math.max(i, 0), last.value)
}
function onKey(e) {
  if (!['ArrowLeft', 'ArrowRight'].includes(e.key)) return
  e.preventDefault()
  const cur = active.value ?? last.value
  active.value = e.key === 'ArrowLeft' ? Math.max(0, cur - 1) : Math.min(last.value, cur + 1)
}
</script>

<template>
  <figure ref="box" class="relative">
    <svg
      :viewBox="`0 0 ${width} ${height}`"
      :height="height"
      class="block w-full touch-none outline-none focus-visible:rounded-lg focus-visible:ring-2 focus-visible:ring-brand"
      tabindex="0"
      role="img"
      aria-label="Ay sonu cüzdan bakiyesi. Ayları gezmek için ok tuşlarını kullan."
      @pointermove="onMove"
      @pointerleave="active = null"
      @keydown="onKey"
      @blur="active = null"
    >
      <g class="text-[11px]">
        <g v-for="t in ticks" :key="t">
          <line :x1="pad.left" :x2="width - pad.right" :y1="y(t)" :y2="y(t)" :stroke="t === 0 ? 'var(--ink-3)' : 'var(--line)'" stroke-width="1" />
          <text :x="pad.left - 8" :y="y(t) + 4" text-anchor="end" fill="var(--ink-3)" class="tabular">{{ compact.format(t) }}</text>
        </g>
        <template v-for="(m, i) in months" :key="m">
          <text v-if="i % every === last % every" :x="x(i)" :y="height - 6" text-anchor="middle" fill="var(--ink-3)">{{ short(m) }}</text>
        </template>
      </g>
      <path :d="path" fill="none" stroke="var(--brand)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
      <template v-for="(v, i) in nums" :key="`p${i}`">
        <circle v-if="v !== null && (i === last || active === i)" :cx="x(i)" :cy="y(v)" r="4" fill="var(--brand)" stroke="var(--surface)" stroke-width="2" />
      </template>
      <line v-if="active !== null" :x1="x(active)" :x2="x(active)" :y1="pad.top" :y2="pad.top + plotH" stroke="var(--ink-3)" stroke-width="1" />
    </svg>
    <div
      v-if="active !== null"
      role="status"
      class="pointer-events-none absolute top-0 rounded-lg border border-line bg-surface px-3 py-2 text-[13px] shadow-2"
      :style="{ left: `${Math.min(Math.max((x(active) / width) * 100, 4), 62)}%` }"
    >
      <span class="block font-semibold text-ink tabular">{{ nums[active] === null ? 'Kayıt yok' : money(nums[active]) }}</span>
      <span class="block text-ink-2 capitalize">{{ long(months[active]) }} sonu</span>
    </div>
    <table class="sr-only">
      <caption>Ay sonu cüzdan bakiyesi</caption>
      <tbody>
        <tr v-for="(m, i) in months" :key="m"><td>{{ long(m) }}</td><td>{{ nums[i] === null ? '—' : money(nums[i]) }}</td></tr>
      </tbody>
    </table>
  </figure>
</template>
