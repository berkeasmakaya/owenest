<script setup>
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ChevronRight, CreditCard, Pencil, Plus } from '@lucide/vue'
import { api, errorText } from '../lib/api'
import { dayWithSuffix, formatDate, formatMoney } from '../lib/format'
import { onSync } from '../lib/sync'
import { useBreakpoint } from '../composables/useBreakpoint'
import PageHeader from '../components/PageHeader.vue'
import CardEditor from '../components/ledger/CardEditor.vue'
import MovementRow from '../components/ledger/MovementRow.vue'
import StatementSheet from '../components/ledger/StatementSheet.vue'
import TransactionComposer from '../components/ledger/TransactionComposer.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const props = defineProps({ id: { type: String, required: true } })
const { isDesktop } = useBreakpoint()
const router = useRouter()
const card = ref(null)
const cards = ref([])
const error = ref('')
const money = (v) => formatMoney(v, card.value?.currency ?? 'TRY')
const day = (d) => formatDate(d, { day: 'numeric', month: 'long' })
const today = new Date().toLocaleDateString('sv-SE')

async function load() {
  error.value = ''
  try {
    const [c, list] = await Promise.all([api(`/ledger/cards/${props.id}/detail/`), api('/ledger/cards/')])
    card.value = c
    cards.value = list
  } catch (err) {
    error.value = errorText(err)
  }
}
watch(() => props.id, load)
onMounted(load)
onSync(load)

const editor = ref(false)
const composer = ref({ open: false, transaction: null })
const statement = ref({ open: false, data: null })
const openStatement = (s) => (statement.value = { open: true, data: { ...s, id: card.value.id, name: card.value.name, currency: card.value.currency } })
function state(s) {
  if (s.paid) return `${day(s.paid_on)} ödendi`
  if (s.closed) return `Son ödeme ${day(s.due)}`
  return `Kesim ${day(s.closing)}, son ödeme ${day(s.due)}`
}
</script>

<template>
  <PageHeader :title="card?.name ?? 'Kart'" :subtitle="card ? `Kesim ayın ${dayWithSuffix(card.statement_day)}, son ödeme ayın ${dayWithSuffix(card.due_day)}` : ''" back="/ledger">
    <template v-if="isDesktop && card" #actions>
      <UiButton variant="secondary" :icon="Pencil" @click="editor = true">Kartı düzenle</UiButton>
      <UiButton :icon="Plus" @click="composer = { open: true, transaction: null }">Harcama ekle</UiButton>
    </template>
  </PageHeader>

  <div class="space-y-5 px-4 pb-28 lg:space-y-6 lg:px-10 lg:pb-12">
    <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-4 py-3 text-sm text-neg">{{ error }} <button type="button" class="font-medium underline" @click="load">Tekrar dene</button></p>

    <template v-if="!card && !error">
      <UiSkeleton class="h-28" />
      <UiSkeleton class="h-64" />
    </template>

    <template v-else-if="card">
      <section aria-label="Kart borcu" class="flex items-end justify-between gap-4 rounded-2xl border border-line bg-surface p-5 shadow-1 lg:p-6">
        <div>
          <p class="text-sm text-ink-2">Ödenecek kart borcun</p>
          <p class="mt-1 text-[30px] leading-9 font-semibold tracking-tight tabular" :class="Number(card.debt) && 'text-neg'">{{ money(card.debt) }}</p>
        </div>
        <button v-if="!isDesktop" type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-ink" aria-label="Kartı düzenle" @click="editor = true">
          <Pencil class="size-4" aria-hidden="true" />
        </button>
      </section>

      <div v-if="!card.statements.length" class="rounded-2xl border border-dashed border-line bg-surface">
        <UiEmpty :icon="CreditCard" title="Bu kartla harcama yok" text="Harcama eklerken &quot;Nasıl ödedin?&quot; kısmından bu kartı seç. Eski bir harcamayı da açıp kartını değiştirebilirsin.">
          <UiButton :icon="Plus" @click="composer = { open: true, transaction: null }">Harcama ekle</UiButton>
        </UiEmpty>
      </div>

      <section v-for="s in card.statements" :key="s.closing" :aria-label="`${day(s.closing)} ekstresi`">
        <button type="button" class="mb-1.5 flex w-full cursor-pointer items-center gap-3 px-1 text-left" @click="openStatement(s)">
          <span class="min-w-0 flex-1">
            <span class="block text-[15px] font-semibold">{{ !s.closed ? 'Bu dönem' : `${day(s.closing)} ekstresi` }}</span>
            <span class="block text-sm text-ink-3">{{ state(s) }} · {{ s.count }} harcama</span>
          </span>
          <span class="font-semibold tabular" :class="!s.paid && 'text-neg'">{{ money(s.amount) }}</span>
          <ChevronRight class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
        </button>
        <ul class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
          <li v-for="r in s.items" :key="r.key">
            <MovementRow :row="r" hide-card @edit-tx="(t) => (composer = { open: true, transaction: t })" />
          </li>
        </ul>
      </section>
    </template>
  </div>

  <button
    v-if="!isDesktop && card"
    type="button"
    class="press fixed right-4 bottom-[calc(5.25rem+env(safe-area-inset-bottom))] z-20 flex h-14 cursor-pointer items-center gap-2 rounded-2xl bg-brand px-5 font-semibold text-brand-ink shadow-2"
    @click="composer = { open: true, transaction: null }"
  >
    <Plus class="size-5" aria-hidden="true" />Harcama
  </button>

  <CardEditor v-model:open="editor" :card="card" @deleted="router.replace('/ledger')" />
  <StatementSheet v-model:open="statement.open" :statement="statement.data" />
  <TransactionComposer v-model:open="composer.open" :transaction="composer.transaction" :default-date="today" :default-currency="card?.currency ?? 'TRY'" :cards="cards" :default-pay="card ? String(card.id) : ''" />
</template>
