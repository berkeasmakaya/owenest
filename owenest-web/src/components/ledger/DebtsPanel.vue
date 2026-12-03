<script setup>
import { computed, ref } from 'vue'
import { ChevronRight, Plus, UserRound, UsersRound } from '@lucide/vue'
import { api } from '../../lib/api'
import { formatDate, formatMoney } from '../../lib/format'
import UiButton from '../ui/UiButton.vue'

const props = defineProps({
  data: { type: Object, default: null },
})
const emit = defineEmits(['add', 'edit'])

const groups = computed(() => {
  const items = props.data?.items ?? []
  return [
    { kind: 'debt', title: 'Borçların', empty: 'Ödenecek bir şey yok.', rows: items.filter((i) => i.kind === 'debt') },
    { kind: 'credit', title: 'Alacakların', empty: 'Bekleyen alacak yok.', rows: items.filter((i) => i.kind === 'credit') },
  ]
})
const settled = ref(null)
const money = (v, c) => formatMoney(v, c)
const day = (d) => (d ? formatDate(d, { day: 'numeric', month: 'short' }) : '')

function meta(i) {
  if (i.source === 'personal') return [i.kind === 'credit' ? 'Borç verdin' : 'Borç aldın', day(i.date), i.note].filter(Boolean).join(' · ')
  const who = i.people.length ? (i.kind === 'debt' ? `${i.people.join(', ')} ödedi` : `${i.people.join(', ')} ödeyecek`) : ''
  const partial = i.amount !== i.full ? `payın ${money(i.full, i.currency)}` : ''
  return [i.nest_name, day(i.date), who, partial].filter(Boolean).join(' · ')
}
function asLoan(i) {
  return { id: i.loan_id, direction: i.kind === 'credit' ? 'lent' : 'borrowed', person: i.title, amount: i.amount, currency: i.currency, date: i.date, note: i.note ?? '', settled_on: null }
}
async function toggleSettled() {
  settled.value = settled.value ? null : await api('/ledger/loans/').catch(() => [])
}
defineExpose({ refreshSettled: async () => settled.value && (settled.value = await api('/ledger/loans/').catch(() => [])) })
</script>

<template>
  <section aria-label="Alacak ve borçlar" class="space-y-4">
    <div class="flex items-center justify-between gap-3">
      <p class="text-sm text-ink-2">Gelir ve giderden ayrı tutulur.</p>
      <UiButton variant="secondary" size="sm" :icon="Plus" @click="emit('add')">Ekle</UiButton>
    </div>

    <div v-for="g in groups" :key="g.kind">
      <h3 class="mb-1.5 px-1 text-sm text-ink-2">{{ g.title }}</h3>
      <p v-if="!g.rows.length" class="rounded-2xl border border-dashed border-line bg-surface px-4 py-3 text-sm text-ink-3">{{ g.empty }}</p>
      <ul v-else class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
        <li v-for="(i, n) in g.rows" :key="`${i.source}${i.loan_id ?? i.expense_id ?? 'x'}-${i.nest_id ?? ''}-${n}`">
          <component
            :is="i.source === 'group' ? 'RouterLink' : 'button'"
            v-bind="i.source === 'group' ? { to: `/nests/${i.nest_id}` } : { type: 'button' }"
            class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left hover:bg-surface-2"
            @click="i.source === 'personal' && emit('edit', asLoan(i))"
          >
            <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
              <component :is="i.source === 'group' ? UsersRound : UserRound" class="size-[18px]" aria-hidden="true" />
            </span>
            <span class="min-w-0 flex-1">
              <span class="block truncate font-medium">{{ i.title }}</span>
              <span class="block truncate text-sm text-ink-3">{{ meta(i) }}</span>
            </span>
            <span class="font-semibold tabular" :class="g.kind === 'debt' ? 'text-neg' : 'text-pos'">{{ money(i.amount, i.currency) }}</span>
            <ChevronRight v-if="i.source === 'group'" class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
          </component>
        </li>
      </ul>
    </div>

    <div>
      <button type="button" class="cursor-pointer px-1 text-sm text-ink-2 underline" @click="toggleSettled">
        {{ settled ? 'Kapananları gizle' : 'Kapanan kişisel kayıtlar' }}
      </button>
      <ul v-if="settled?.length" class="mt-2 divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
        <li v-for="l in settled" :key="l.id">
          <button type="button" class="flex w-full cursor-pointer items-center gap-3 px-4 py-2.5 text-left text-ink-2 hover:bg-surface-2" @click="emit('edit', l)">
            <span class="min-w-0 flex-1 truncate">{{ l.person }} · {{ l.direction === 'lent' ? 'verdin' : 'aldın' }} · kapandı {{ day(l.settled_on) }}</span>
            <span class="tabular">{{ money(l.amount, l.currency) }}</span>
          </button>
        </li>
      </ul>
      <p v-else-if="settled" class="mt-2 px-1 text-sm text-ink-3">Kapanan kayıt yok.</p>
    </div>
  </section>
</template>
