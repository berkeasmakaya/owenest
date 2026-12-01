<script setup>
import { computed } from 'vue'
import { TriangleAlert } from '@lucide/vue'
import { ledgerCategory } from '../../lib/ledgerCategories'
import { formatMoney } from '../../lib/format'

const props = defineProps({
  categories: { type: Array, required: true },
  currency: { type: String, default: 'TRY' },
})
const money = (v) => formatMoney(v, props.currency)
const rows = computed(() => props.categories.filter((c) => Number(c.total) > 0 || c.budget))
const max = computed(() => Math.max(1, ...rows.value.map((c) => Math.max(Number(c.total), Number(c.budget ?? 0)))))
const pct = (v) => `${(Number(v) / max.value) * 100}%`
const over = (c) => (c.budget && Number(c.total) > Number(c.budget) ? Number(c.total) - Number(c.budget) : 0)
const hasGroup = computed(() => rows.value.some((c) => Number(c.group) > 0))
const hasBudget = computed(() => rows.value.some((c) => c.budget))
</script>

<template>
  <figure>
    <figcaption class="mb-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[13px] text-ink-2">
      <span class="flex items-center gap-1.5"><span class="size-2.5 rounded-sm bg-series-own" aria-hidden="true"></span>Kendi harcaman</span>
      <span v-if="hasGroup" class="flex items-center gap-1.5"><span class="size-2.5 rounded-sm bg-series-group" aria-hidden="true"></span>Grup payın</span>
      <span v-if="hasBudget" class="flex items-center gap-1.5"><span class="h-3 w-0.5 rounded-full bg-ink" aria-hidden="true"></span>Bütçe</span>
    </figcaption>

    <ul class="space-y-1">
      <li
        v-for="c in rows"
        :key="c.category"
        tabindex="0"
        class="group relative grid grid-cols-[7.5rem_minmax(0,1fr)] items-center gap-3 rounded-lg px-1 py-2 outline-none hover:bg-surface-2 focus-visible:bg-surface-2 focus-visible:ring-2 focus-visible:ring-brand"
        :aria-label="`${ledgerCategory[c.category]?.label}: ${money(c.total)}${c.budget ? `, bütçe ${money(c.budget)}` : ''}`"
      >
        <span class="flex min-w-0 items-center gap-2 text-sm text-ink">
          <component :is="ledgerCategory[c.category]?.icon" class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
          <span class="truncate">{{ ledgerCategory[c.category]?.label ?? c.category }}</span>
        </span>
        <span class="min-w-0">
          <span class="relative flex h-3 items-center">
            <span class="flex h-3 gap-0.5" :style="{ width: pct(c.total) }">
              <span v-if="Number(c.own)" class="h-full bg-series-own last:rounded-r" :style="{ flexGrow: Number(c.own) }"></span>
              <span v-if="Number(c.group)" class="h-full bg-series-group last:rounded-r" :style="{ flexGrow: Number(c.group) }"></span>
            </span>
            <span v-if="c.budget" class="absolute top-1/2 h-5 w-0.5 -translate-y-1/2 rounded-full bg-ink" :style="{ left: `calc(${pct(c.budget)} - 1px)` }" aria-hidden="true"></span>
          </span>
          <span class="mt-1 flex items-center gap-2 text-[13px]">
            <span class="font-medium text-ink tabular">{{ money(c.total) }}</span>
            <span v-if="over(c)" class="flex items-center gap-1 text-neg">
              <TriangleAlert class="size-3.5" aria-hidden="true" />{{ money(over(c)) }} aşıldı
            </span>
            <span v-else-if="c.budget" class="text-ink-3">/ {{ money(c.budget) }}</span>
          </span>
        </span>
        <span
          role="tooltip"
          class="pointer-events-none invisible absolute right-2 -top-2 z-10 -translate-y-full rounded-lg border border-line bg-surface px-3 py-2 text-[13px] opacity-0 shadow-2 transition-opacity group-hover:visible group-hover:opacity-100 group-focus-visible:visible group-focus-visible:opacity-100"
        >
          <span class="block font-semibold text-ink tabular">{{ money(c.total) }}</span>
          <span v-if="Number(c.own)" class="flex items-center gap-1.5 text-ink-2"><span class="h-0.5 w-3 bg-series-own"></span>Kendi: {{ money(c.own) }}</span>
          <span v-if="Number(c.group)" class="flex items-center gap-1.5 text-ink-2"><span class="h-0.5 w-3 bg-series-group"></span>Grup payı: {{ money(c.group) }}</span>
          <span v-if="c.budget" class="block text-ink-2">Bütçe: {{ money(c.budget) }}</span>
        </span>
      </li>
    </ul>
  </figure>
</template>
