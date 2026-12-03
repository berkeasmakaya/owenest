<script setup>
import { computed } from 'vue'
import { ArrowLeftRight } from '@lucide/vue'
import { useBreakpoint } from '../../composables/useBreakpoint'
import { categoryMap } from '../../lib/categories'
import { formatDate, formatMoney } from '../../lib/format'

const props = defineProps({
  expenses: { type: Array, required: true },
  nest: { type: Object, required: true },
  meId: { type: Number, required: true },
  payments: { type: Array, default: () => [] },
  // Oldest loaded expense date; older payments wait for "load more".
  until: { type: String, default: null },
})
defineEmits(['open', 'payment'])
const { isDesktop } = useBreakpoint()
const money = (v) => formatMoney(v, props.nest.currency)

const payers = (e) => e.payers.map((p) => (p.user.id === props.meId ? 'Sen' : p.user.label)).join(', ')
function mine(e) {
  const share = Number(e.shares.find((s) => s.user.id === props.meId)?.amount ?? 0)
  const paid = Number(e.payers.find((p) => p.user.id === props.meId)?.amount ?? 0)
  const net = paid - share
  if (!share && !paid) return { text: 'Seni ilgilendirmiyor', tone: 'text-ink-3' }
  if (net > 0) return { text: `${money(net)} alacaklısın`, tone: 'text-pos' }
  if (net < 0) return { text: `${money(-net)} borçlusun`, tone: 'text-neg' }
  return { text: 'Payını ödedin', tone: 'text-ink-3' }
}

const who = (u) => (u.id === props.meId ? 'Sen' : u.label)
const whom = (u) => (u.id === props.meId ? 'sana' : u.label)
const payTone = (p) => (p.to_user.id === props.meId ? 'text-pos' : p.from_user.id === props.meId ? 'text-ink-2' : 'text-ink-3')

// Expenses and payments together, newest first.
const rows = computed(() => {
  const pays = props.payments.filter((p) => !props.until || p.date >= props.until).map((p) => ({ ...p, isPayment: true }))
  return [...props.expenses, ...pays].sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : (b.created_at ?? '').localeCompare(a.created_at ?? '')))
})

// Group rows under month headings.
const groups = computed(() => {
  const out = []
  for (const e of rows.value) {
    const label = formatDate(e.date, { month: 'long', year: 'numeric' })
    if (out.at(-1)?.label !== label) out.push({ label, rows: [] })
    out.at(-1).rows.push(e)
  }
  return out
})
</script>

<template>
  <div v-if="!isDesktop" class="space-y-5">
    <section v-for="g in groups" :key="g.label">
      <h3 class="mb-2 px-1 text-sm font-medium text-ink-2 capitalize">{{ g.label }}</h3>
      <ul class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
        <li v-for="e in g.rows" :key="e.isPayment ? `p${e.id}` : e.id">
          <button v-if="e.isPayment" type="button" class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left active:bg-surface-2" @click="$emit('payment', e)">
            <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
              <ArrowLeftRight class="size-[18px]" aria-hidden="true" />
            </span>
            <span class="min-w-0 flex-1">
              <span class="block truncate font-medium">{{ who(e.from_user) }} → {{ whom(e.to_user) }}</span>
              <span class="line-clamp-2 block text-sm break-words text-ink-3">{{ formatDate(e.date) }} · Ödeme<template v-if="e.note"> · {{ e.note }}</template></span>
            </span>
            <span class="font-semibold tabular" :class="payTone(e)">{{ money(e.amount) }}</span>
          </button>
          <button v-else type="button" class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left active:bg-surface-2" @click="$emit('open', e)">
            <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
              <component :is="categoryMap[e.category]?.icon" class="size-[18px]" aria-hidden="true" />
            </span>
            <span class="min-w-0 flex-1">
              <span class="block truncate font-medium">{{ e.title }}</span>
              <span class="block truncate text-sm text-ink-3">{{ formatDate(e.date) }} · {{ payers(e) }} ödedi</span>
              <span v-if="e.note" class="line-clamp-2 block text-sm break-words text-ink-3 italic">{{ e.note }}</span>
            </span>
            <span class="text-right">
              <span class="block font-semibold tabular">{{ money(e.amount) }}</span>
              <span class="block text-xs" :class="mine(e).tone">{{ mine(e).text }}</span>
            </span>
          </button>
        </li>
      </ul>
    </section>
  </div>

  <div v-else class="overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
    <table class="w-full text-left text-[15px]">
      <thead class="border-b border-line text-[13px] text-ink-3">
        <tr>
          <th scope="col" class="w-24 px-4 py-3 font-medium">Tarih</th>
          <th scope="col" class="px-4 py-3 font-medium">Harcama</th>
          <th scope="col" class="px-4 py-3 font-medium">Ödeyen</th>
          <th scope="col" class="px-4 py-3 text-right font-medium">Tutar</th>
          <th scope="col" class="px-4 py-3 text-right font-medium">Senin için</th>
        </tr>
      </thead>
      <tbody class="divide-y divide-line">
        <template v-for="e in rows" :key="e.isPayment ? `p${e.id}` : e.id">
          <tr v-if="e.isPayment" class="cursor-pointer transition-colors hover:bg-surface-2" @click="$emit('payment', e)">
            <td class="px-4 py-3 text-ink-2 tabular">{{ formatDate(e.date) }}</td>
            <td class="px-4 py-3">
              <span class="flex items-center gap-2.5 font-medium">
                <ArrowLeftRight class="size-4 shrink-0 text-ink-3" aria-hidden="true" />{{ who(e.from_user) }} → {{ whom(e.to_user) }}
              </span>
              <span v-if="e.note" class="mt-0.5 block pl-6.5 text-sm text-ink-3">{{ e.note }}</span>
            </td>
            <td class="px-4 py-3 text-ink-2">Ödeme</td>
            <td class="px-4 py-3 text-right font-semibold tabular" :class="payTone(e)">{{ money(e.amount) }}</td>
            <td class="px-4 py-3 text-right text-sm text-ink-3">{{ e.to_user.id === meId ? 'Sana geldi' : e.from_user.id === meId ? 'Sen ödedin' : '' }}</td>
          </tr>
          <tr v-else class="cursor-pointer transition-colors hover:bg-surface-2" @click="$emit('open', e)">
            <td class="px-4 py-3 text-ink-2 tabular">{{ formatDate(e.date) }}</td>
            <td class="px-4 py-3">
              <button type="button" class="flex cursor-pointer items-center gap-2.5 text-left font-medium" @click.stop="$emit('open', e)">
                <component :is="categoryMap[e.category]?.icon" class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
                {{ e.title }}
              </button>
              <span v-if="e.note" class="mt-0.5 block pl-6.5 text-sm text-ink-3">{{ e.note }}</span>
            </td>
            <td class="max-w-48 truncate px-4 py-3 text-ink-2">{{ payers(e) }}</td>
            <td class="px-4 py-3 text-right font-semibold tabular">{{ money(e.amount) }}</td>
            <td class="px-4 py-3 text-right text-sm" :class="mine(e).tone">{{ mine(e).text }}</td>
          </tr>
        </template>
      </tbody>
    </table>
  </div>
</template>
