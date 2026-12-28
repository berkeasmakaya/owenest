<script setup>
import { computed } from 'vue'
import { ArrowDownLeft, ArrowUpRight, ChevronRight, CreditCard, HandCoins, PiggyBank, UsersRound } from '@lucide/vue'
import { formatDate, formatMoney } from '../../lib/format'
import { ledgerCategory } from '../../lib/ledgerCategories'
import { categoryMap } from '../../lib/categories'

const props = defineProps({ row: { type: Object, required: true }, hideCard: Boolean })
const emit = defineEmits(['edit-tx', 'edit-loan', 'edit-card'])

const amount = computed(() => Number(props.row.amount))
const amountText = computed(() => `${amount.value > 0 ? '+' : '−'}${formatMoney(Math.abs(amount.value), props.row.currency)}`)
const join = (...parts) => parts.filter(Boolean).join(' · ')
const day = (d) => formatDate(d, { day: 'numeric', month: 'short' })
// Card purchases are not cash yet; shown muted.
const cash = computed(() => props.row.cash !== false)

// Title, detail line, icon and target for every movement type.
const view = computed(() => {
  const r = props.row
  switch (r.type) {
    case 'tx': {
      const t = r.tx
      const cat = ledgerCategory[t.category]
      const repeat = t.repeat ? (t.repeat.count ? `Taksit ${t.repeat.seq}/${t.repeat.count}` : 'Her ay') : ''
      return {
        title: t.title || cat?.label,
        meta: join(r.card_name && !props.hideCard ? `${r.card_name} ile, ekstre ${day(r.card_due)}` : '', t.title && t.title !== cat?.label ? cat?.label : '', repeat, t.note),
        icon: cat?.icon,
        tone: t.kind === 'income' ? 'bg-pos-soft text-pos' : 'bg-surface-2 text-ink-2',
        action: () => emit('edit-tx', t),
      }
    }
    case 'group': {
      const rest = Number(r.share) < Math.abs(amount.value) ? 'kalanı alacağın' : ''
      return {
        title: r.title,
        meta: join(r.nest_name, `sen ödedin, payın ${formatMoney(r.share, r.currency)}`, rest, r.note),
        icon: categoryMap[r.category]?.icon,
        badge: true,
        to: `/nests/${r.nest_id}`,
      }
    }
    case 'settlement':
      return {
        title: amount.value < 0 ? `${r.person} kişisine ödedin` : `${r.person} sana ödedi`,
        meta: join(r.nest_name, 'grup ödemesi', r.note),
        icon: amount.value < 0 ? ArrowUpRight : ArrowDownLeft,
        to: `/nests/${r.nest_id}`,
      }
    case 'loan': {
      const lent = r.direction === 'lent'
      const title = r.event === 'open' ? (lent ? `${r.person} kişisine borç verdin` : `${r.person} kişisinden borç aldın`) : lent ? `${r.person} borcunu geri ödedi` : `${r.person} kişisine borcunu ödedin`
      const loan = { id: r.loan_id, direction: r.direction, person: r.person, amount: Math.abs(amount.value).toFixed(2), currency: r.currency, date: r.loan_date, note: r.note, settled_on: r.settled_on }
      return { title, meta: join('Kişisel', r.note), icon: HandCoins, action: () => emit('edit-loan', loan) }
    }
    case 'saving':
      return {
        title: r.direction === 'in' ? 'Birikime aktardın' : 'Birikimden aldın',
        meta: join('Gider sayılmaz', r.note),
        icon: PiggyBank,
        to: '/birikim',
      }
    case 'card':
      return {
        title: `${r.card_name} ekstresi ödendi`,
        meta: join(`${day(r.closing)} kesim`, `${r.count} harcama`, r.custom ? '' : 'son ödeme günü'),
        icon: CreditCard,
        action: () => emit('edit-card', { id: r.card_id, name: r.card_name, currency: r.currency, closing: r.closing, due: r.due, paid_on: r.date, custom: r.custom, amount: Math.abs(amount.value).toFixed(2), count: r.count }),
      }
    default:
      return { title: '', meta: '' }
  }
})
</script>

<template>
  <component
    :is="view.to ? 'RouterLink' : 'button'"
    v-bind="view.to ? { to: view.to } : { type: 'button' }"
    class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left hover:bg-surface-2"
    @click="view.action?.()"
  >
    <span class="relative grid size-10 shrink-0 place-items-center rounded-xl" :class="view.tone ?? 'bg-surface-2 text-ink-2'">
      <component :is="view.icon" class="size-[18px]" aria-hidden="true" />
      <span v-if="view.badge" class="absolute -right-1 -bottom-1 grid size-5 place-items-center rounded-full bg-series-group text-[#1a1200] ring-2 ring-surface">
        <UsersRound class="size-3" aria-hidden="true" />
      </span>
    </span>
    <span class="min-w-0 flex-1">
      <span class="block truncate font-medium">{{ view.title }}</span>
      <span v-if="view.meta" class="line-clamp-2 block text-sm break-words text-ink-3">{{ view.meta }}</span>
    </span>
    <span class="font-semibold whitespace-nowrap tabular" :class="!cash ? 'font-medium text-ink-3' : amount > 0 && 'text-pos'" :title="cash ? undefined : 'Kartla; cüzdandan ekstre ödenince düşer'">{{ amountText }}</span>
    <ChevronRight v-if="view.to" class="-mr-1 size-4 shrink-0 text-ink-3" aria-hidden="true" />
  </component>
</template>
