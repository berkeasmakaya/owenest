<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { formatMoney } from '../../lib/format'

const props = defineProps({
  cumulative: { type: Array, required: true },
  month: { type: String, required: true },
  budget: { type: [String, Number], default: null },
  currency: { type: String, default: 'TRY' },
})

const box = ref(null)
const width = ref(600)
const height = 200
const pad = { top: 16, right: 16, bottom: 26, left: 52 }
let observer

onMounted(() => {
  observer = new ResizeObserver(([entry]) => (width.value = Math.max(280, entry.contentRect.width)))
  observer.observe(box.value)
})
onBeforeUnmount(() => observer?.disconnect())

const today = new Date()
const isCurrent = computed(() => props.month === today.toLocaleDateString('sv-SE').slice(0, 7))
// Do not draw future days of the current month.
const values = computed(() => {
  const all = props.cumulative.map(Number)
  return isCurrent.value ? all.slice(0, today.getDate()) : all
})
const days = computed(() => props.cumulative.length)
const budgetValue = computed(() => (props.budget ? Number(props.budget) : null))
const yMax = computed(() => {
  const top = Math.max(1, ...values.value, budgetValue.value ?? 0)
  const step = 10 ** Math.floor(Math.log10(top))
  return Math.ceil((top * 1.1) / step) * step
})
const plotW = computed(() => width.value - pad.left - pad.right)
const plotH = height - pad.top - pad.bottom
const x = (i) => pad.left + (days.value > 1 ? (i / (days.value - 1)) * plotW.value : 0)
const y = (v) => pad.top + plotH - (v / yMax.value) * plotH

const path = computed(() => values.value.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join(''))
const area = computed(() =>
  values.value.length ? `${path.value}L${x(values.value.length - 1)},${y(0)}L${x(0)},${y(0)}Z` : '',
)
const ticks = computed(() => [0, 0.5, 1].map((f) => f * yMax.value))
const compact = new Intl.NumberFormat('tr-TR', { notation: 'compact', maximumFractionDigits: 1 })
const money = (v) => formatMoney(v, props.currency)
const last = computed(() => values.value.length - 1)

const active = ref(null)
function onMove(event) {
  const rect = event.currentTarget.getBoundingClientRect()
  const px = ((event.clientX - rect.left) / rect.width) * width.value
  const i = Math.round(((px - pad.left) / plotW.value) * (days.value - 1))
  active.value = Math.min(Math.max(i, 0), last.value)
}
function onKey(event) {
  if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return
  event.preventDefault()
  const cur = active.value ?? last.value
  active.value = { ArrowLeft: Math.max(0, cur - 1), ArrowRight: Math.min(last.value, cur + 1), Home: 0, End: last.value }[event.key]
}
const dayLabel = (i) => new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'long' }).format(new Date(`${props.month}-${String(i + 1).padStart(2, '0')}`))
const overBudget = computed(() => budgetValue.value !== null && values.value.at(-1) > budgetValue.value)
</script>

<template>
  <figure ref="box" class="relative">
    <svg
      :viewBox="`0 0 ${width} ${height}`"
      :height="height"
      class="block w-full touch-none outline-none focus-visible:rounded-lg focus-visible:ring-2 focus-visible:ring-brand"
      tabindex="0"
      role="img"
      :aria-label="`Ay içinde toplam harcama; son değer ${money(values.at(-1) ?? 0)}${budgetValue ? `, bütçe ${money(budgetValue)}` : ''}. Günleri gezmek için ok tuşlarını kullan.`"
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
        <text :x="x(0)" :y="height - 6" fill="var(--ink-3)">1</text>
        <text :x="x(days - 1)" :y="height - 6" text-anchor="end" fill="var(--ink-3)">{{ days }}</text>
      </g>

      <g v-if="budgetValue !== null">
        <line :x1="pad.left" :x2="width - pad.right" :y1="y(budgetValue)" :y2="y(budgetValue)" stroke="var(--ink-2)" stroke-width="1.5" />
        <text :x="width - pad.right" :y="y(budgetValue) - 6" text-anchor="end" fill="var(--ink-2)" class="text-[11px] font-medium">Bütçe {{ money(budgetValue) }}</text>
      </g>

      <path v-if="area" :d="area" fill="var(--series-own)" opacity="0.1" />
      <path :d="path" fill="none" stroke="var(--series-own)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
      <circle v-if="last >= 0" :cx="x(last)" :cy="y(values[last])" r="4" fill="var(--series-own)" stroke="var(--surface)" stroke-width="2" />

      <g v-if="active !== null">
        <line :x1="x(active)" :x2="x(active)" :y1="pad.top" :y2="y(0)" stroke="var(--ink-3)" stroke-width="1" />
        <circle :cx="x(active)" :cy="y(values[active])" r="4" fill="var(--series-own)" stroke="var(--surface)" stroke-width="2" />
      </g>
    </svg>

    <div
      v-if="active !== null"
      role="status"
      class="pointer-events-none absolute top-0 rounded-lg border border-line bg-surface px-3 py-2 text-[13px] shadow-2"
      :style="{ left: `${Math.min(Math.max((x(active) / width) * 100, 12), 72)}%` }"
    >
      <span class="block font-semibold text-ink tabular">{{ money(values[active]) }}</span>
      <span class="block text-ink-2">{{ dayLabel(active) }} itibarıyla</span>
    </div>

    <figcaption class="mt-2 text-[13px] text-ink-2">
      <template v-if="overBudget">Bütçe {{ money(values.at(-1) - budgetValue) }} aşıldı.</template>
      <template v-else-if="budgetValue !== null">Bütçeden {{ money(budgetValue - (values.at(-1) ?? 0)) }} kaldı.</template>
      <template v-else>Bütçe belirlersen burada çizgi olarak görünür.</template>
    </figcaption>

    <table class="sr-only">
      <caption>Günlük toplam harcama</caption>
      <thead><tr><th scope="col">Gün</th><th scope="col">Toplam</th></tr></thead>
      <tbody>
        <tr v-for="(v, i) in values" :key="i"><td>{{ dayLabel(i) }}</td><td>{{ money(v) }}</td></tr>
      </tbody>
    </table>
  </figure>
</template>
