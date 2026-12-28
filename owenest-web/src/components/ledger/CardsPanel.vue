<script setup>
import { ChevronRight, CreditCard, Pencil } from '@lucide/vue'
import { formatDate, formatMoney } from '../../lib/format'

// Unpaid card statements, per card.
defineProps({ cards: { type: Array, required: true } })
const emit = defineEmits(['edit-card', 'open-statement'])
const day = (d) => formatDate(d, { day: 'numeric', month: 'short' })
const asStatement = (c, s) => ({ ...s, id: c.id, name: c.name, currency: c.currency })
</script>

<template>
  <div class="space-y-3">
    <div v-for="c in cards" :key="c.id" class="overflow-hidden rounded-xl border border-line">
      <div class="flex items-center gap-3 bg-surface-2 px-4 py-2.5">
        <CreditCard class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
        <RouterLink :to="`/ledger/kart/${c.id}`" class="min-w-0 flex-1 truncate text-sm font-medium underline decoration-line underline-offset-2 hover:decoration-ink-3">{{ c.name }}</RouterLink>
        <span class="text-sm font-semibold tabular" :class="Number(c.debt) && 'text-neg'">{{ formatMoney(c.debt, c.currency) }}</span>
        <button type="button" class="-my-2 -mr-2 grid size-9 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface hover:text-ink" :aria-label="`${c.name} kartını düzenle`" @click="emit('edit-card', c)">
          <Pencil class="size-4" aria-hidden="true" />
        </button>
      </div>
      <p v-if="!c.statements.length" class="px-4 py-3 text-sm text-ink-3">Ödenmemiş ekstre yok.</p>
      <ul v-else class="divide-y divide-line">
        <li v-for="s in c.statements" :key="s.closing">
          <button type="button" class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left hover:bg-surface-2" @click="emit('open-statement', asStatement(c, s))">
            <span class="min-w-0 flex-1">
              <span class="block truncate font-medium">{{ s.closed ? `${day(s.closing)} ekstresi` : 'Bu dönem' }}</span>
              <span class="block truncate text-sm text-ink-3">
                {{ s.closed ? `Son ödeme ${day(s.due)}` : `Kesim ${day(s.closing)}` }} · {{ s.count }} harcama
              </span>
            </span>
            <span class="font-semibold tabular">{{ formatMoney(s.amount, c.currency) }}</span>
            <ChevronRight class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
          </button>
        </li>
      </ul>
    </div>
  </div>
</template>
