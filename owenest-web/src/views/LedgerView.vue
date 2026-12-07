<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ChartLine, ChevronLeft, ChevronRight, PiggyBank, Plus, Target, TriangleAlert, WalletMinimal } from '@lucide/vue'
import { api, errorText } from '../lib/api'
import { formatDate, formatMoney } from '../lib/format'
import { onSync } from '../lib/sync'
import { useBreakpoint } from '../composables/useBreakpoint'
import PageHeader from '../components/PageHeader.vue'
import BudgetEditor from '../components/ledger/BudgetEditor.vue'
import CardEditor from '../components/ledger/CardEditor.vue'
import CardsPanel from '../components/ledger/CardsPanel.vue'
import CategoryBars from '../components/ledger/CategoryBars.vue'
import DebtsPanel from '../components/ledger/DebtsPanel.vue'
import LoanComposer from '../components/ledger/LoanComposer.vue'
import MovementRow from '../components/ledger/MovementRow.vue'
import PlanList from '../components/ledger/PlanList.vue'
import SpendingLine from '../components/ledger/SpendingLine.vue'
import StatementSheet from '../components/ledger/StatementSheet.vue'
import TransactionComposer from '../components/ledger/TransactionComposer.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiIconButton from '../components/ui/UiIconButton.vue'
import UiSegmented from '../components/ui/UiSegmented.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const { isDesktop } = useBreakpoint()
const thisMonth = new Date().toLocaleDateString('sv-SE').slice(0, 7)
const route = useRoute()
const router = useRouter()
const validMonth = (v) => (typeof v === 'string' && /^\d{4}-(0[1-9]|1[0-2])$/.test(v) && v <= thisMonth ? v : thisMonth)
// Month lives in the URL so reloads, back and resizes keep it.
const month = computed({
  get: () => validMonth(route.query.ay),
  set: (v) => router.replace({ query: { ...route.query, ay: v === thisMonth ? undefined : v } }),
})
const overview = ref(null)
const error = ref('')
const currency = ref('TRY')
const tab = ref('list')
const composer = ref({ open: false, transaction: null })
const showBudget = ref(false)
const plans = ref(null)
const debts = computed(() => overview.value?.debts ?? null)
const debtsPanel = ref(null)
const loanComposer = ref({ open: false, loan: null })

const monthLabel = computed(() => new Intl.DateTimeFormat('tr-TR', { month: 'long', year: 'numeric' }).format(new Date(`${month.value}-01`)))
const current = computed(() => overview.value?.currencies.find((c) => c.currency === currency.value) ?? null)
const currencyOptions = computed(() => (overview.value?.currencies ?? []).map((c) => ({ value: c.currency, label: c.currency })))
const cashNet = computed(() => Number(current.value?.cash_net ?? 0))
const balance = computed(() => Number(current.value?.balance ?? 0))
const cards = computed(() => overview.value?.cards?.cards ?? [])
const currencyCards = computed(() => cards.value.filter((c) => c.currency === currency.value))
const cardEditor = ref({ open: false, card: null })
const statement = ref({ open: false, data: null })
const openCard = (card = null) => (cardEditor.value = { open: true, card })
const openStatement = (data) => (statement.value = { open: true, data })
const money = (v, c = currency.value) => formatMoney(v, c)
const defaultDate = computed(() => (month.value === thisMonth ? new Date().toLocaleDateString('sv-SE') : `${month.value}-01`))

const meter = computed(() => {
  if (!current.value?.budget) return null
  const spent = Number(current.value.expense)
  const budget = Number(current.value.budget)
  const ratio = spent / budget
  const tone = ratio > 1 ? 'neg' : ratio >= 0.8 ? 'warn' : 'brand'
  return { spent, budget, ratio, tone, pct: Math.min(100, ratio * 100) }
})
const meterFill = { brand: 'bg-brand', warn: 'bg-warn', neg: 'bg-neg' }
const meterTrack = { brand: 'bg-brand-soft', warn: 'bg-warn-soft', neg: 'bg-neg-soft' }

// Real money movements, grouped by day (already newest first).
const days = computed(() => {
  const out = []
  for (const row of overview.value?.movements ?? []) {
    if (out.at(-1)?.date !== row.date) out.push({ date: row.date, rows: [] })
    out.at(-1).rows.push(row)
  }
  return out
})
const empty = computed(() => overview.value && !overview.value.movements.length)
// Savings are TRY only; shown beside the result, not inside it.
const savings = computed(() => {
  const sv = overview.value?.savings
  if (!sv || currency.value !== 'TRY' || (!Number(sv.moved) && !sv.target)) return null
  const moved = Number(sv.moved)
  const target = sv.target ? Number(sv.target) : null
  return { moved, target, pct: target ? Math.min(100, Math.max(0, (moved / target) * 100)) : null }
})

function shift(delta) {
  const d = new Date(`${month.value}-01T12:00:00`)
  d.setMonth(d.getMonth() + delta)
  month.value = d.toLocaleDateString('sv-SE').slice(0, 7)
}

let loading = 0
async function load() {
  const ticket = ++loading
  error.value = ''
  try {
    const o = await api(`/ledger/month/?month=${month.value}`)
    if (ticket !== loading) return // a newer month was asked for
    overview.value = o
    if (!o.currencies.some((c) => c.currency === currency.value)) currency.value = o.currencies[0]?.currency ?? 'TRY'
  } catch (err) {
    error.value = errorText(err)
  }
}
const add = () => (composer.value = { open: true, transaction: null })
const edit = (t) => (composer.value = { open: true, transaction: t })
const debtTotals = computed(() => debts.value?.totals?.[currency.value] ?? null)
const openLoan = (loan = null) => (loanComposer.value = { open: true, loan })
// Writes already trigger a sync reload; these refresh side lists.
const loanSaved = () => debtsPanel.value?.refreshSettled()
const saved = () => plans.value?.load()

watch(month, load)
onMounted(load)
onSync(load)
</script>

<template>
  <PageHeader title="Cüzdan" :subtitle="isDesktop ? 'Elindeki paranın hareketi, harcamaların ve alacak-borcun. Sadece sen görürsün.' : 'Sadece sen görürsün'">
    <template v-if="isDesktop" #actions>
      <UiButton variant="secondary" :icon="ChartLine" to="/ledger/genel">Genel durum</UiButton>
      <UiButton variant="secondary" :icon="Target" @click="showBudget = true">Bütçe</UiButton>
      <UiButton :icon="Plus" @click="add">Kayıt ekle</UiButton>
    </template>
  </PageHeader>

  <div class="space-y-5 px-4 pb-28 lg:space-y-6 lg:px-10 lg:pb-12">
    <div class="flex flex-wrap items-center gap-3">
      <div class="flex items-center rounded-xl border border-line bg-surface p-1 shadow-1">
        <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-2 hover:bg-surface-2" aria-label="Önceki ay" @click="shift(-1)">
          <ChevronLeft class="size-5" aria-hidden="true" />
        </button>
        <p class="w-36 text-center text-[15px] font-medium capitalize" aria-live="polite">{{ monthLabel }}</p>
        <button
          type="button"
          class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-2 hover:bg-surface-2 disabled:cursor-not-allowed disabled:opacity-40"
          aria-label="Sonraki ay"
          :disabled="month >= thisMonth"
          @click="shift(1)"
        >
          <ChevronRight class="size-5" aria-hidden="true" />
        </button>
      </div>
      <UiSegmented v-if="currencyOptions.length > 1" v-model="currency" label="Para birimi" :options="currencyOptions" />
      <div v-if="!isDesktop" class="ml-auto flex">
        <UiIconButton :icon="ChartLine" label="Genel durum" to="/ledger/genel" />
        <UiIconButton :icon="Target" label="Bütçe" @click="showBudget = true" />
      </div>
    </div>

    <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-4 py-3 text-sm text-neg">{{ error }} <button type="button" class="font-medium underline" @click="load">Tekrar dene</button></p>

    <template v-if="!overview && !error">
      <UiSkeleton class="h-36" />
      <UiSkeleton class="h-64" />
    </template>

    <template v-else-if="overview">
      <!-- Month: cash in and out, then what was spent -->
      <section aria-label="Ay özeti" class="rounded-2xl border border-line bg-surface p-5 shadow-1 lg:p-6">
        <div class="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p class="text-sm text-ink-2">
              <template v-if="month === thisMonth">Cüzdanında şu an</template>
              <template v-else><span class="capitalize">{{ monthLabel }}</span> sonunda</template>
            </p>
            <p class="mt-1 text-[30px] leading-9 font-semibold tracking-tight tabular lg:text-4xl lg:leading-11" :class="balance < 0 && 'text-neg'">
              {{ balance < 0 ? '−' : '' }}{{ money(Math.abs(balance)) }}
            </p>
            <RouterLink v-if="!current?.has_opening" to="/ledger/genel" class="mt-1 inline-block text-sm text-ink-3 underline decoration-line underline-offset-2 hover:text-ink">
              Sadece kayıtlardan hesaplanıyor. Başlangıç bakiyeni gir.
            </RouterLink>
          </div>
          <dl class="grid grid-cols-3 gap-4 text-sm lg:flex lg:gap-8">
            <div><dt class="text-ink-3">Bu ay giren</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.cash_in ?? 0) }}</dd></div>
            <div><dt class="text-ink-3">Çıkan</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.cash_out ?? 0) }}</dd></div>
            <div>
              <dt class="text-ink-3">Fark</dt>
              <dd class="mt-0.5 text-[15px] font-medium tabular" :class="cashNet > 0 ? 'text-pos' : cashNet < 0 && 'text-neg'">{{ cashNet > 0 ? '+' : cashNet < 0 ? '−' : '' }}{{ money(Math.abs(cashNet)) }}</dd>
            </div>
          </dl>
        </div>
        <dl class="mt-4 grid grid-cols-3 gap-4 border-t border-line pt-4 text-sm">
          <div><dt class="text-ink-3">Gelir</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.income ?? 0) }}</dd></div>
          <div><dt class="text-ink-3">Kendi giderin</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.own_expense ?? 0) }}</dd></div>
          <div><dt class="text-ink-3">Grup payın</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.group_expense ?? 0) }}</dd></div>
        </dl>
        <RouterLink v-if="savings" to="/birikim" class="mt-4 block border-t border-line pt-3 text-sm">
          <span class="flex items-center gap-2">
            <PiggyBank class="size-4 text-ink-3" aria-hidden="true" />
            <span class="whitespace-nowrap text-ink-3">Birikime ayrılan</span>
            <span class="font-medium whitespace-nowrap tabular">{{ money(savings.moved) }}</span>
            <span v-if="savings.target" class="ml-auto whitespace-nowrap text-ink-3 tabular" :title="`Aylık hedef ${money(savings.target)}`">hedef: %{{ Math.round(savings.pct) }}</span>
          </span>
          <span v-if="savings.target" class="mt-2 block h-1.5 overflow-hidden rounded-full bg-brand-soft" aria-hidden="true">
            <span class="block h-full rounded-full" :class="savings.pct >= 100 ? 'bg-pos' : 'bg-brand'" :style="{ width: `${savings.pct}%` }"></span>
          </span>
        </RouterLink>
        <div v-if="meter" class="mt-5">
          <div class="mb-1.5 flex items-center justify-between gap-3 text-sm whitespace-nowrap">
            <span class="flex items-center gap-1.5 text-ink-2">
              <TriangleAlert v-if="meter.tone !== 'brand'" class="size-4" :class="meter.tone === 'neg' ? 'text-neg' : 'text-warn'" aria-hidden="true" />
              {{ meter.ratio > 1 ? `${money(meter.spent - meter.budget)} aşıldı` : `Bütçe %${Math.round(meter.ratio * 100)}` }}
            </span>
            <span class="text-ink-2 tabular">{{ money(meter.spent) }} / {{ money(meter.budget) }}</span>
          </div>
          <div
            class="h-2 overflow-hidden rounded-full"
            :class="meterTrack[meter.tone]"
            role="meter"
            :aria-valuenow="Math.round(meter.ratio * 100)"
            aria-valuemin="0"
            aria-valuemax="100"
            aria-label="Bütçe kullanımı"
          >
            <div class="h-full rounded-full transition-[width] duration-500" :class="meterFill[meter.tone]" :style="{ width: `${meter.pct}%` }"></div>
          </div>
        </div>
      </section>

      <!-- Debts: current state, not tied to the month -->
      <section aria-label="Alacak ve borçlar" class="rounded-2xl border border-line bg-surface p-5 shadow-1 lg:p-6">
        <div class="mb-4 flex items-start justify-between gap-4">
          <div>
            <h2 class="text-[15px] font-semibold">Alacak ve borçların</h2>
            <p class="text-sm text-ink-3">Şu anki durum; gruplar, kişisel borçlar ve kartlar.</p>
          </div>
          <UiButton variant="secondary" size="sm" :icon="Plus" @click="openLoan()">Kişisel</UiButton>
        </div>
        <dl class="mb-4 grid grid-cols-2 gap-4 text-sm">
          <div class="rounded-xl bg-surface-2 px-3.5 py-3">
            <dt class="text-ink-3">Alacağın</dt>
            <dd class="mt-0.5 text-lg font-semibold tabular" :class="Number(debtTotals?.credit) && 'text-pos'">{{ money(debtTotals?.credit ?? 0) }}</dd>
          </div>
          <div class="rounded-xl bg-surface-2 px-3.5 py-3">
            <dt class="text-ink-3">Borcun</dt>
            <dd class="mt-0.5 text-lg font-semibold tabular" :class="Number(debtTotals?.debt) && 'text-neg'">{{ money(debtTotals?.debt ?? 0) }}</dd>
          </div>
        </dl>
        <DebtsPanel ref="debtsPanel" :data="debts" @edit="openLoan" />
        <div v-if="currencyCards.length" class="mt-5 border-t border-line pt-4">
          <div class="mb-1.5 flex items-center justify-between gap-3 px-1">
            <h3 class="text-sm text-ink-2">Kart borcun</h3>
            <button type="button" class="cursor-pointer text-sm text-ink-2 underline" @click="openCard()">Kart ekle</button>
          </div>
          <CardsPanel :cards="currencyCards" @edit-card="openCard" @open-statement="openStatement" />
        </div>
        <button v-else-if="!cards.length" type="button" class="mt-4 cursor-pointer px-1 text-left text-sm text-ink-2 underline" @click="openCard()">
          Kredi kartı kullanıyorsan ekle
        </button>
      </section>

      <UiSegmented
        v-if="!isDesktop"
        v-model="tab"
        label="Görünüm"
        :options="[
          { value: 'list', label: 'Hareketler' },
          { value: 'charts', label: 'Analiz' },
        ]"
      />

      <div class="lg:grid lg:grid-cols-[minmax(0,1fr)_26rem] lg:items-start lg:gap-8">
        <section v-if="isDesktop || tab === 'list'" aria-label="Hareketler">
          <h2 v-if="isDesktop" class="mb-3 text-[15px] font-semibold">Hareketler</h2>
          <PlanList ref="plans" class="mb-4" />
          <div v-if="empty" class="rounded-2xl border border-dashed border-line bg-surface">
            <UiEmpty :icon="WalletMinimal" title="Bu ay hareket yok" text="Maaşını, faturalarını ya da günlük harcamalarını ekle. Senin ödediğin grup harcamaları ve yaptığın ödemeler burada kendiliğinden görünür.">
              <UiButton :icon="Plus" @click="add">Kayıt ekle</UiButton>
            </UiEmpty>
          </div>
          <div v-else class="space-y-4">
            <section v-for="d in days" :key="d.date">
              <h3 class="mb-1.5 px-1 text-sm text-ink-2">{{ formatDate(d.date, { weekday: 'long', day: 'numeric', month: 'long' }) }}</h3>
              <ul class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
                <li v-for="r in d.rows" :key="r.key">
                  <MovementRow :row="r" @edit-tx="edit" @edit-loan="openLoan" @edit-card="openStatement" />
                </li>
              </ul>
            </section>
          </div>
        </section>

        <aside v-if="isDesktop || tab === 'charts'" class="space-y-5 lg:sticky lg:top-6" aria-label="Analiz">
          <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
            <h2 class="mb-4 text-[15px] font-semibold">Ay içinde harcama</h2>
            <SpendingLine v-if="current?.cumulative.length" :cumulative="current.cumulative" :month="month" :budget="current.budget" :currency="currency" />
            <p v-else class="text-sm text-ink-3">Bu ay harcama yok.</p>
          </section>
          <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
            <h2 class="mb-3 text-[15px] font-semibold">Kategorilere göre</h2>
            <CategoryBars v-if="current?.categories.length" :categories="current.categories" :currency="currency" />
            <p v-else class="text-sm text-ink-3">Bu ay kategoriye düşen harcama yok.</p>
          </section>
        </aside>
      </div>
    </template>
  </div>

  <button
    v-if="!isDesktop"
    type="button"
    class="press fixed right-4 bottom-[calc(5.25rem+env(safe-area-inset-bottom))] z-20 flex h-14 cursor-pointer items-center gap-2 rounded-2xl bg-brand px-5 font-semibold text-brand-ink shadow-2"
    @click="add"
  >
    <Plus class="size-5" aria-hidden="true" />Kayıt
  </button>

  <TransactionComposer v-model:open="composer.open" :transaction="composer.transaction" :default-date="defaultDate" :default-currency="currency" :cards="cards" @saved="saved" />
  <LoanComposer v-model:open="loanComposer.open" :loan="loanComposer.loan" :default-currency="currency" @saved="loanSaved" />
  <CardEditor v-model:open="cardEditor.open" :card="cardEditor.card" />
  <StatementSheet v-model:open="statement.open" :statement="statement.data" />
  <BudgetEditor v-model:open="showBudget" :currency="currency" :current="current" :savings-target="overview?.savings?.target ?? null" />
</template>
