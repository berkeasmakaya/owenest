<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../../lib/api'
import { formatDate, formatMoney } from '../../lib/format'

const props = defineProps({ nestId: { type: Number, required: true } })
const items = ref([])

async function load() {
  items.value = (await api(`/ledger/debts/?nest=${props.nestId}`).catch(() => ({ items: [] }))).items
}
onMounted(load)
defineExpose({ load })
</script>

<template>
  <section v-if="items.length" aria-label="Açık kalemlerin" class="rounded-2xl border border-line bg-surface px-4 pt-3 pb-1 shadow-1">
    <h2 class="text-sm font-medium text-ink-2">{{ items[0].kind === 'debt' ? 'Ödenmemiş paylar' : 'Sana ödenmemiş paylar' }}</h2>
    <ul class="divide-y divide-line">
      <li v-for="(i, n) in items" :key="n" class="flex items-center gap-3 py-2.5">
        <span class="min-w-0 flex-1">
          <span class="block truncate text-[15px] font-medium">{{ i.title }}</span>
          <span class="block truncate text-sm text-ink-3">
            {{ [i.date && formatDate(i.date, { day: 'numeric', month: 'short' }), i.people.join(', '), i.amount !== i.full && `payın ${formatMoney(i.full, i.currency)}`].filter(Boolean).join(' · ') }}
          </span>
        </span>
        <span class="font-semibold tabular" :class="i.kind === 'debt' ? 'text-neg' : 'text-pos'">{{ formatMoney(i.amount, i.currency) }}</span>
      </li>
    </ul>
  </section>
</template>
