<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ChevronLeft, ChevronRight, PiggyBank, Plus, Target, TriangleAlert, UsersRound, WalletMinimal } from '@lucide/vue'
import { api, errorText, nextPath } from '../lib/api'
import { formatDate, formatMoney } from '../lib/format'
import { ledgerCategory } from '../lib/ledgerCategories'
import { categoryMap } from '../lib/categories'
import { useBreakpoint } from '../composables/useBreakpoint'
import PageHeader from '../components/PageHeader.vue'
import BudgetEditor from '../components/ledger/BudgetEditor.vue'
import CategoryBars from '../components/ledger/CategoryBars.vue'
import DebtsPanel from '../components/ledger/DebtsPanel.vue'
import LoanComposer from '../components/ledger/LoanComposer.vue'
import PlanList from '../components/ledger/PlanList.vue'
import SpendingLine from '../components/ledger/SpendingLine.vue'
import TransactionComposer from '../components/ledger/TransactionComposer.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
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
const transactions = ref([])
const shares = ref([])
const savingMoves = ref([])
const next = ref(null)
const error = ref('')
const currency = ref('TRY')
const tab = ref('list')
const composer = ref({ open: false, transaction: null })
const showBudget = ref(false)
const plans = ref(null)
const debts = ref(null)
const debtsPanel = ref(null)
const loanComposer = ref({ open: false, loan: null })

const monthLabel = computed(() => new Intl.DateTimeFormat('tr-TR', { month: 'long', year: 'numeric' }).format(new Date(`${month.value}-01`)))
const current = computed(() => overview.value?.currencies.find((c) => c.currency === currency.value) ?? null)
const currencyOptions = computed(() => (overview.value?.currencies ?? []).map((c) => ({ value: c.currency, label: c.currency })))
const net = computed(() => Number(current.value?.net ?? 0))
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

// Own records and group shares, newest day first.
const days = computed(() => {
  const rows = [
    ...transactions.value.map((t) => ({ type: 'tx', key: `t${t.id}`, date: t.date, item: t })),
    ...shares.value.map((s) => ({ type: 'share', key: `s${s.expense_id}`, date: s.date, item: s })),
    ...savingMoves.value.map((m) => ({ type: 'save', key: `v${m.id}`, date: m.date, item: m })),
  ].sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0))
  const out = []
  for (const row of rows) {
    if (out.at(-1)?.date !== row.date) out.push({ date: row.date, rows: [] })
    out.at(-1).rows.push(row)
  }
  return out
})
const empty = computed(() => overview.value && !transactions.value.length && !shares.value.length && !savingMoves.value.length)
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

async function load() {
  error.value = ''
  const q = `?month=${month.value}`
  try {
    const [o, page, s, d, m] = await Promise.all([
      api(`/ledger/overview/${q}`),
      api(`/ledger/transactions/${q}`),
      api(`/ledger/group-shares/${q}`),
      api('/ledger/debts/'),
      api(`/savings/moves/${q}`).catch(() => []),
    ])
    debts.value = d
    savingMoves.value = m
    overview.value = o
    transactions.value = page.results
    next.value = nextPath(page.next)
    shares.value = s
    if (!o.currencies.some((c) => c.currency === currency.value)) currency.value = o.currencies[0]?.currency ?? 'TRY'
  } catch (err) {
    error.value = errorText(err)
  }
}
async function loadMore() {
  const page = await api(next.value)
  transactions.value.push(...page.results)
  next.value = nextPath(page.next)
}
const add = () => (composer.value = { open: true, transaction: null })
const edit = (t) => (composer.value = { open: true, transaction: t })
const txName = (t) => t.title || ledgerCategory[t.category]?.label
function txMeta(t) {
  const parts = t.title ? [ledgerCategory[t.category]?.label] : []
  if (t.repeat) parts.push(t.repeat.count ? `Taksit ${t.repeat.seq}/${t.repeat.count}` : 'Her ay')
  if (t.note) parts.push(t.note)
  return parts.join(' · ')
}
function shareMeta(s) {
  if (s.paid_by_me) return 'sen ödedin'
  if (s.paid_by?.length === 1) return `${s.paid_by[0]} ödedi`
  return 'grup payın'
}
// Expense ids whose share is still unpaid.
const unpaid = computed(() => new Set((debts.value?.items ?? []).filter((i) => i.kind === 'debt' && i.expense_id).map((i) => i.expense_id)))
const debtTotals = computed(() => debts.value?.totals?.[currency.value] ?? null)
const openLoan = (loan = null) => (loanComposer.value = { open: true, loan })
function loanSaved() {
  load()
  debtsPanel.value?.refreshSettled()
}
function showDebts() {
  if (!isDesktop.value) tab.value = 'debts'
}
function saved() {
  load()
  plans.value?.load()
}

watch(month, load)
onMounted(load)
</script>

<template>
  <PageHeader title="Cüzdan" :subtitle="isDesktop ? 'Gelirlerin, giderlerin ve gruplardaki payın. Sadece sen görürsün.' : 'Sadece sen görürsün'">
    <template v-if="isDesktop" #actions>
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
      <UiButton v-if="!isDesktop" variant="ghost" :icon="Target" class="ml-auto" @click="showBudget = true">Bütçe</UiButton>
    </div>

    <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-4 py-3 text-sm text-neg">{{ error }} <button type="button" class="font-medium underline" @click="load">Tekrar dene</button></p>

    <template v-if="!overview && !error">
      <UiSkeleton class="h-36" />
      <UiSkeleton class="h-64" />
    </template>

    <template v-else-if="overview">
      <!-- Summary -->
      <section aria-label="Ay özeti" class="rounded-2xl border border-line bg-surface p-5 shadow-1 lg:p-6">
        <div class="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p class="text-sm text-ink-2">{{ monthLabel }} sonucu</p>
            <p class="mt-1 text-[30px] leading-9 font-semibold tracking-tight lg:text-4xl lg:leading-11">
              <span :class="net > 0 ? 'text-pos' : net < 0 ? 'text-neg' : ''">{{ money(Math.abs(net)) }}</span>
              <span class="ml-2 text-lg font-medium text-ink-2 lg:text-xl">{{ net > 0 ? 'artıdasın' : net < 0 ? 'eksidesin' : 'denk' }}</span>
            </p>
          </div>
          <dl class="grid grid-cols-3 gap-4 text-sm lg:flex lg:gap-8">
            <div><dt class="text-ink-3">Gelir</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.income ?? 0) }}</dd></div>
            <div><dt class="text-ink-3">Kendi giderin</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.own_expense ?? 0) }}</dd></div>
            <div><dt class="text-ink-3">Grup payın</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(current?.group_expense ?? 0) }}</dd></div>
          </dl>
        </div>
        <button
          v-if="debtTotals && (Number(debtTotals.credit) || Number(debtTotals.debt))"
          type="button"
          class="mt-4 flex w-full cursor-pointer items-center gap-4 border-t border-line pt-3 text-left text-sm"
          @click="showDebts"
        >
          <span class="whitespace-nowrap text-ink-3">Alacak <span class="font-medium text-pos tabular">{{ money(debtTotals.credit) }}</span></span>
          <span class="whitespace-nowrap text-ink-3">Borç <span class="font-medium text-neg tabular">{{ money(debtTotals.debt) }}</span></span>
          <span v-if="isDesktop" class="ml-auto text-ink-3">Gelir-giderden ayrı tutulur</span>
          <ChevronRight v-else class="ml-auto size-4 shrink-0 text-ink-3" aria-hidden="true" />
        </button>
        <RouterLink v-if="savings" to="/birikim" class="mt-3 block border-t border-line pt-3 text-sm">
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

      <UiSegmented
        v-if="!isDesktop"
        v-model="tab"
        label="Görünüm"
        :options="[
          { value: 'list', label: 'Hareketler' },
          { value: 'debts', label: 'Alacak-borç' },
          { value: 'charts', label: 'Analiz' },
        ]"
      />

      <div class="lg:grid lg:grid-cols-[minmax(0,1fr)_26rem] lg:items-start lg:gap-8">
        <!-- Movements -->
        <section v-if="isDesktop || tab === 'list'" aria-label="Hareketler">
          <h2 v-if="isDesktop" class="mb-3 text-[15px] font-semibold">Hareketler</h2>
          <PlanList ref="plans" class="mb-4" @changed="load" />
          <div v-if="empty" class="rounded-2xl border border-dashed border-line bg-surface">
            <UiEmpty :icon="WalletMinimal" title="Bu ay hareket yok" text="Maaşını, faturalarını ya da günlük harcamalarını ekle. Gruplardaki payların burada kendiliğinden görünür.">
              <UiButton :icon="Plus" @click="add">Kayıt ekle</UiButton>
            </UiEmpty>
          </div>
          <div v-else class="space-y-4">
            <section v-for="d in days" :key="d.date">
              <h3 class="mb-1.5 px-1 text-sm text-ink-2">{{ formatDate(d.date, { weekday: 'long', day: 'numeric', month: 'long' }) }}</h3>
              <ul class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
                <li v-for="r in d.rows" :key="r.key">
                  <button v-if="r.type === 'tx'" type="button" class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left hover:bg-surface-2" @click="edit(r.item)">
                    <span class="grid size-10 shrink-0 place-items-center rounded-xl" :class="r.item.kind === 'income' ? 'bg-pos-soft text-pos' : 'bg-surface-2 text-ink-2'">
                      <component :is="ledgerCategory[r.item.category]?.icon" class="size-[18px]" aria-hidden="true" />
                    </span>
                    <span class="min-w-0 flex-1">
                      <span class="block truncate font-medium">{{ txName(r.item) }}</span>
                      <span v-if="txMeta(r.item)" class="block truncate text-sm text-ink-3">{{ txMeta(r.item) }}</span>
                    </span>
                    <span class="font-semibold tabular" :class="r.item.kind === 'income' && 'text-pos'">
                      {{ r.item.kind === 'income' ? '+' : '−' }}{{ money(r.item.amount, r.item.currency) }}
                    </span>
                  </button>
                  <RouterLink v-else-if="r.type === 'save'" to="/birikim" class="flex items-center gap-3 px-4 py-3 hover:bg-surface-2">
                    <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
                      <PiggyBank class="size-[18px]" aria-hidden="true" />
                    </span>
                    <span class="min-w-0 flex-1">
                      <span class="block truncate font-medium">{{ r.item.direction === 'in' ? 'Birikime ayrıldı' : 'Birikimden geldi' }}</span>
                      <span class="block truncate text-sm text-ink-3">{{ r.item.note || 'Birikim' }}</span>
                    </span>
                    <span class="font-semibold tabular text-ink-2">{{ r.item.direction === 'in' ? '−' : '+' }}{{ money(r.item.amount, 'TRY') }}</span>
                  </RouterLink>
                  <RouterLink v-else :to="`/nests/${r.item.nest_id}`" class="flex items-center gap-3 px-4 py-3 hover:bg-surface-2">
                    <span class="relative grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
                      <component :is="categoryMap[r.item.category]?.icon" class="size-[18px]" aria-hidden="true" />
                      <span class="absolute -right-1 -bottom-1 grid size-5 place-items-center rounded-full bg-series-group text-[#1a1200] ring-2 ring-surface">
                        <UsersRound class="size-3" aria-hidden="true" />
                      </span>
                    </span>
                    <span class="min-w-0 flex-1">
                      <span class="block truncate font-medium">{{ r.item.title }}</span>
                      <span class="block truncate text-sm text-ink-3">{{ r.item.nest_name }} · {{ shareMeta(r.item) }}</span>
                    </span>
                    <span v-if="unpaid.has(r.item.expense_id)" class="shrink-0 rounded-full bg-neg-soft px-2 py-0.5 text-xs font-medium text-neg">Ödenmedi</span>
                    <span class="font-semibold tabular">−{{ money(r.item.amount, r.item.currency) }}</span>
                  </RouterLink>
                </li>
              </ul>
            </section>
            <UiButton v-if="next" variant="secondary" block @click="loadMore">Daha fazla göster</UiButton>
          </div>
        </section>

        <!-- Charts -->
        <DebtsPanel v-if="!isDesktop && tab === 'debts'" ref="debtsPanel" :data="debts" @add="openLoan()" @edit="openLoan" />

        <aside v-if="isDesktop || tab === 'charts'" class="space-y-5 lg:sticky lg:top-6" aria-label="Analiz">
          <section v-if="isDesktop" class="rounded-2xl border border-line bg-surface p-5 shadow-1">
            <h2 class="mb-3 text-[15px] font-semibold">Alacak ve borçlar</h2>
            <DebtsPanel ref="debtsPanel" :data="debts" @add="openLoan()" @edit="openLoan" />
          </section>
          <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
            <h2 class="mb-4 text-[15px] font-semibold">Ay içinde harcama</h2>
            <SpendingLine v-if="current" :cumulative="current.cumulative" :month="month" :budget="current.budget" :currency="currency" />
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

  <TransactionComposer v-model:open="composer.open" :transaction="composer.transaction" :default-date="defaultDate" :default-currency="currency" @saved="saved" />
  <LoanComposer v-model:open="loanComposer.open" :loan="loanComposer.loan" :default-currency="currency" @saved="loanSaved" />
  <BudgetEditor v-model:open="showBudget" :currency="currency" :current="current" :savings-target="overview?.savings?.target ?? null" @saved="load" />
</template>
