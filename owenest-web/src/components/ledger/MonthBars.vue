<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { formatMoney } from '../../lib/format'

// Grouped bars per month; series: [{ label, color, values }].
const props = defineProps({
  months: { type: Array, required: true },
  series: { type: Array, required: true },
  currency: { type: String, default: 'TRY' },
  label: { type: String, required: true },
})

const box = ref(null)
const width = ref(600)
const height = 200
const pad = { top: 12, right: 8, bottom: 24, left: 48 }
let observer
onMounted(() => {
  observer = new ResizeObserver(([e]) => (width.value = Math.max(280, e.contentRect.width)))
  observer.observe(box.value)
})
onBeforeUnmount(() => observer?.disconnect())

const yMax = computed(() => {
  const top = Math.max(1, ...props.series.flatMap((s) => s.values.map(Number)))
  const step = 10 ** Math.floor(Math.log10(top))
  return Math.ceil((top * 1.1) / step) * step
})
const plotW = computed(() => width.value - pad.left - pad.right)
const plotH = height - pad.top - pad.bottom
const slot = computed(() => plotW.value / props.months.length)
const barW = computed(() => Math.max(3, Math.min(14, (slot.value * 0.7 - 2 * (props.series.length - 1)) / props.series.length)))
const groupW = computed(() => barW.value * props.series.length + 2 * (props.series.length - 1))
const bx = (m, s) => pad.left + m * slot.value + (slot.value - groupW.value) / 2 + s * (barW.value + 2)
const y = (v) => pad.top + plotH - (v / yMax.value) * plotH
const ticks = computed(() => [0, 0.5, 1].map((f) => f * yMax.value))
const compact = new Intl.NumberFormat('tr-TR', { notation: 'compact', maximumFractionDigits: 1 })
const short = (m) => new Intl.DateTimeFormat('tr-TR', { month: 'short' }).format(new Date(`${m}-01T12:00:00`))
const long = (m) => new Intl.DateTimeFormat('tr-TR', { month: 'long', year: 'numeric' }).format(new Date(`${m}-01T12:00:00`))
const money = (v) => formatMoney(v, props.currency)
// Rounded top, square base on the axis.
function bar(x, v) {
  const top = y(v)
  const h = y(0) - top
  if (h <= 0) return ''
  const r = Math.min(4, barW.value / 2, h)
  return `M${x},${y(0)}V${top + r}Q${x},${top} ${x + r},${top}H${x + barW.value - r}Q${x + barW.value},${top} ${x + barW.value},${top + r}V${y(0)}Z`
}

const active = ref(null)
function onMove(e) {
  const rect = e.currentTarget.getBoundingClientRect()
  const px = ((e.clientX - rect.left) / rect.width) * width.value
  active.value = Math.min(props.months.length - 1, Math.max(0, Math.floor((px - pad.left) / slot.value)))
}
function onKey(e) {
  const last = props.months.length - 1
  if (!['ArrowLeft', 'ArrowRight'].includes(e.key)) return
  e.preventDefault()
  const cur = active.value ?? last
  active.value = e.key === 'ArrowLeft' ? Math.max(0, cur - 1) : Math.min(last, cur + 1)
}
const every = computed(() => (width.value < 420 ? 2 : 1))
</script>

<template>
  <figure ref="box" class="relative">
    <div v-if="series.length > 1" class="mb-2 flex gap-4 text-[13px] text-ink-2">
      <span v-for="s in series" :key="s.label" class="flex items-center gap-1.5"><span class="size-2.5 rounded-sm" :style="{ background: s.color }"></span>{{ s.label }}</span>
    </div>
    <svg
      :viewBox="`0 0 ${width} ${height}`"
      :height="height"
      class="block w-full touch-none outline-none focus-visible:rounded-lg focus-visible:ring-2 focus-visible:ring-brand"
      tabindex="0"
      role="img"
      :aria-label="`${label}. Ayları gezmek için ok tuşlarını kullan.`"
      @pointermove="onMove"
      @pointerleave="active = null"
      @keydown="onKey"
      @blur="active = null"
    >
      <g class="text-[11px]">
        <g v-for="t in ticks" :key="t">
          <line :x1="pad.left" :x2="width - pad.right" :y1="y(t)" :y2="y(t)" stroke="var(--line)" stroke-width="1" />
          <text :x="pad.left - 8" :y="y(t) + 4" text-anchor="end" fill="var(--ink-3)" class="tabular">{{ compact.format(t) }}</text>
        </g>
        <template v-for="(m, i) in months" :key="m">
          <text v-if="i % every === (months.length - 1) % every" :x="pad.left + i * slot + slot / 2" :y="height - 6" text-anchor="middle" fill="var(--ink-3)">{{ short(m) }}</text>
        </template>
      </g>
      <rect v-if="active !== null" :x="pad.left + active * slot" :y="pad.top" :width="slot" :height="plotH" fill="var(--surface-2)" />
      <template v-for="(m, i) in months" :key="`b${m}`">
        <path v-for="(s, j) in series" :key="s.label" :d="bar(bx(i, j), Number(s.values[i]))" :fill="s.color" />
      </template>
    </svg>
    <div
      v-if="active !== null"
      role="status"
      class="pointer-events-none absolute top-6 rounded-lg border border-line bg-surface px-3 py-2 text-[13px] shadow-2"
      :style="{ left: `${Math.min(Math.max(((pad.left + active * slot) / width) * 100, 4), 62)}%` }"
    >
      <span class="block font-medium text-ink capitalize">{{ long(months[active]) }}</span>
      <span v-for="s in series" :key="s.label" class="flex items-center gap-1.5 text-ink-2">
        <span class="size-2 rounded-sm" :style="{ background: s.color }"></span>{{ s.label }} <span class="ml-auto pl-3 font-medium text-ink tabular">{{ money(s.values[active]) }}</span>
      </span>
    </div>
    <table class="sr-only">
      <caption>{{ label }}</caption>
      <thead><tr><th scope="col">Ay</th><th v-for="s in series" :key="s.label" scope="col">{{ s.label }}</th></tr></thead>
      <tbody>
        <tr v-for="(m, i) in months" :key="m"><td>{{ long(m) }}</td><td v-for="s in series" :key="s.label">{{ money(s.values[i]) }}</td></tr>
      </tbody>
    </table>
  </figure>
</template>
