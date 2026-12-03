<script setup>
import { computed, onMounted, ref } from 'vue'
import { ArrowDownToLine, ArrowUpFromLine, Flag, PiggyBank, Plus } from '@lucide/vue'
import { api, errorText } from '../lib/api'
import { formatDate, formatMoney } from '../lib/format'
import { formatQuantity, kindMap, unitOf } from '../lib/savings'
import { useBreakpoint } from '../composables/useBreakpoint'
import PageHeader from '../components/PageHeader.vue'
import AssetDetail from '../components/savings/AssetDetail.vue'
import CashMoveComposer from '../components/savings/CashMoveComposer.vue'
import GoalEditor from '../components/savings/GoalEditor.vue'
import TradeComposer from '../components/savings/TradeComposer.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const { isDesktop } = useBreakpoint()
const data = ref(null)
const moves = ref([])
const error = ref('')
const showAllMoves = ref(false)
const showClosed = ref(false)
const cashForm = ref({ open: false, direction: 'in' })
const trade = ref({ open: false, asset: null, side: 'buy' })
const detail = ref({ open: false, id: null })
const goalForm = ref({ open: false, goal: null })

const money = (v) => formatMoney(v, 'TRY')
const signed = (v) => `${Number(v) > 0 ? '+' : ''}${money(v)}`
const tone = (v) => (Number(v) > 0 ? 'text-pos' : Number(v) < 0 ? 'text-neg' : 'text-ink-2')
const openAssets = computed(() => data.value?.assets.filter((a) => a.open) ?? [])
const closedAssets = computed(() => data.value?.assets.filter((a) => !a.open) ?? [])
const profit = computed(() => (data.value ? Number(data.value.unrealized) + Number(data.value.realized) : 0))
const detailAsset = computed(() => data.value?.assets.find((a) => a.id === detail.value.id) ?? null)
const empty = computed(() => data.value && !data.value.assets.length && Number(data.value.cash) === 0 && !moves.value.length)

async function load() {
  error.value = ''
  try {
    const [s, m] = await Promise.all([api('/savings/summary/'), api('/savings/moves/')])
    data.value = s
    moves.value = m
  } catch (err) {
    error.value = errorText(err)
  }
}
const addCash = (direction = 'in') => (cashForm.value = { open: true, direction })
const buy = (asset = null) => {
  detail.value.open = false
  trade.value = { open: true, asset, side: 'buy' }
}
const sell = (asset) => {
  detail.value.open = false
  trade.value = { open: true, asset, side: 'sell' }
}
const openGoal = (goal = null) => (goalForm.value = { open: true, goal })
const deadlineText = (d) => formatDate(d, { month: 'long', year: 'numeric' })

onMounted(load)
</script>

<template>
  <PageHeader title="Birikim" :subtitle="isDesktop ? 'Kenara koyduğun para, yatırımların ve hedeflerin. Sadece sen görürsün.' : 'Sadece sen görürsün'">
    <template v-if="isDesktop" #actions>
      <UiButton variant="secondary" :icon="ArrowDownToLine" @click="addCash('in')">Para ekle</UiButton>
      <UiButton :icon="Plus" @click="buy()">Yatırım ekle</UiButton>
    </template>
  </PageHeader>

  <div class="space-y-5 px-4 pb-28 lg:space-y-6 lg:px-10 lg:pb-12">
    <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-4 py-3 text-sm text-neg">{{ error }} <button type="button" class="font-medium underline" @click="load">Tekrar dene</button></p>

    <template v-if="!data && !error">
      <UiSkeleton class="h-40" />
      <UiSkeleton class="h-56" />
    </template>

    <template v-else-if="data">
      <!-- Totals -->
      <section aria-label="Toplam birikim" class="rounded-2xl border border-line bg-surface p-5 shadow-1 lg:p-6">
        <div class="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <p class="text-sm text-ink-2">Toplam birikim</p>
            <p class="mt-1 text-[32px] leading-9 font-semibold tracking-tight tabular lg:text-4xl lg:leading-11">{{ money(data.total) }}</p>
          </div>
          <dl class="grid grid-cols-3 gap-4 text-sm lg:flex lg:gap-8">
            <div><dt class="text-ink-3">Nakit</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(data.cash) }}</dd></div>
            <div><dt class="text-ink-3">Yatırımlar</dt><dd class="mt-0.5 text-[15px] font-medium tabular">{{ money(data.value) }}</dd></div>
            <div><dt class="text-ink-3">Kâr/zarar</dt><dd class="mt-0.5 text-[15px] font-medium tabular" :class="tone(profit)">{{ signed(profit) }}</dd></div>
          </dl>
        </div>
        <div v-if="!isDesktop" class="mt-5 grid grid-cols-2 gap-2">
          <UiButton variant="secondary" :icon="ArrowDownToLine" @click="addCash('in')">Para ekle</UiButton>
          <UiButton :icon="Plus" @click="buy()">Yatırım ekle</UiButton>
        </div>
      </section>

      <div v-if="empty" class="rounded-2xl border border-dashed border-line bg-surface">
        <UiEmpty :icon="PiggyBank" title="Birikimin burada toplanır" text="Kenara koyduğun parayı ekle, aldığın döviz, altın, hisse ya da fonu kaydet. Ortalama maliyet ve kâr/zarar kendiliğinden hesaplanır.">
          <UiButton :icon="ArrowDownToLine" @click="addCash('in')">Para ekle</UiButton>
        </UiEmpty>
      </div>

      <div v-else class="lg:grid lg:grid-cols-[minmax(0,1fr)_24rem] lg:items-start lg:gap-8">
        <!-- Holdings -->
        <section aria-label="Varlıklar" class="space-y-3">
          <div class="flex items-center justify-between px-1">
            <h2 class="text-[15px] font-semibold">Varlıklar</h2>
            <p class="text-xs text-ink-3">Fiyatlar 15–20 dk gecikmeli</p>
          </div>
          <ul v-if="openAssets.length" class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
            <li v-for="a in openAssets" :key="a.id">
              <button type="button" class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left hover:bg-surface-2" @click="detail = { open: true, id: a.id }">
                <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
                  <component :is="kindMap[a.kind]?.icon" class="size-[18px]" aria-hidden="true" />
                </span>
                <span class="min-w-0 flex-1">
                  <span class="block truncate font-medium">{{ a.name }}</span>
                  <span class="block truncate text-sm text-ink-3">
                    {{ formatQuantity(a.quantity) }} {{ unitOf(a) }}<template v-if="a.avg_price"> · ort. {{ money(a.avg_price) }}</template>
                    <template v-if="!a.price"> · fiyat yok</template>
                  </span>
                </span>
                <span class="text-right">
                  <span class="block font-semibold tabular">{{ money(a.value) }}</span>
                  <span v-if="a.unrealized != null" class="block text-sm tabular" :class="tone(a.unrealized)">{{ signed(a.unrealized) }}</span>
                </span>
              </button>
            </li>
          </ul>
          <p v-else class="rounded-2xl border border-dashed border-line bg-surface px-4 py-4 text-sm text-ink-3">
            Henüz yatırım yok. <button type="button" class="cursor-pointer font-medium text-ink underline" @click="buy()">Yatırım ekle</button>
          </p>

          <template v-if="closedAssets.length">
            <button type="button" class="cursor-pointer px-1 text-sm text-ink-2 underline" @click="showClosed = !showClosed">
              {{ showClosed ? 'Satılanları gizle' : `Tamamen satılanlar (${closedAssets.length})` }}
            </button>
            <ul v-if="showClosed" class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface">
              <li v-for="a in closedAssets" :key="a.id">
                <button type="button" class="flex w-full cursor-pointer items-center gap-3 px-4 py-2.5 text-left hover:bg-surface-2" @click="detail = { open: true, id: a.id }">
                  <span class="min-w-0 flex-1 truncate text-ink-2">{{ a.name }}</span>
                  <span class="text-sm tabular" :class="tone(a.realized)">{{ signed(a.realized) }}</span>
                </button>
              </li>
            </ul>
          </template>
        </section>

        <aside class="mt-6 space-y-5 lg:sticky lg:top-6 lg:mt-0">
          <!-- Goals -->
          <section aria-label="Hedefler" class="rounded-2xl border border-line bg-surface p-5 shadow-1">
            <div class="mb-3 flex items-center justify-between">
              <h2 class="text-[15px] font-semibold">Hedefler</h2>
              <UiButton variant="ghost" size="sm" :icon="Plus" @click="openGoal()">Hedef</UiButton>
            </div>
            <p v-if="!data.goals.length" class="text-sm text-ink-3">Bir hedef koy, toplam birikimine göre ilerlemeni görelim.</p>
            <ul v-else class="space-y-4">
              <li v-for="g in data.goals" :key="g.id">
                <button type="button" class="block w-full cursor-pointer text-left" @click="openGoal(g)">
                  <span class="flex items-baseline justify-between gap-3">
                    <span class="flex min-w-0 items-center gap-1.5 font-medium"><Flag class="size-4 shrink-0 text-ink-3" aria-hidden="true" /><span class="truncate">{{ g.title }}</span></span>
                    <span class="shrink-0 text-sm text-ink-2 tabular">%{{ Math.round(g.progress * 100) }}</span>
                  </span>
                  <span
                    class="mt-2 block h-2 overflow-hidden rounded-full bg-brand-soft"
                    role="progressbar"
                    :aria-valuenow="Math.round(g.progress * 100)"
                    aria-valuemin="0"
                    aria-valuemax="100"
                    :aria-label="`${g.title} ilerlemesi`"
                  >
                    <span class="block h-full rounded-full transition-[width] duration-500" :class="g.progress >= 1 ? 'bg-pos' : 'bg-brand'" :style="{ width: `${g.progress * 100}%` }"></span>
                  </span>
                  <span class="mt-1.5 block text-sm text-ink-3">
                    <template v-if="g.progress >= 1">Hedefe ulaştın · {{ money(g.target) }}</template>
                    <template v-else>
                      {{ money(g.left) }} kaldı · hedef {{ money(g.target) }}
                      <template v-if="g.deadline"> · {{ deadlineText(g.deadline) }}</template>
                      <template v-if="g.monthly_needed"><br />Ayda {{ money(g.monthly_needed) }} ayırırsan yetişir</template>
                    </template>
                  </span>
                </button>
              </li>
            </ul>
          </section>

          <!-- Cash -->
          <section aria-label="Nakit" class="rounded-2xl border border-line bg-surface p-5 shadow-1">
            <div class="flex items-baseline justify-between gap-3">
              <h2 class="text-[15px] font-semibold">Nakit</h2>
              <p class="text-lg font-semibold tabular">{{ money(data.cash) }}</p>
            </div>
            <p class="mt-0.5 text-sm text-ink-3">Satışlar buraya gelir, alımlar buradan çıkar.</p>
            <div class="mt-3 flex gap-2">
              <UiButton variant="secondary" size="sm" :icon="ArrowDownToLine" @click="addCash('in')">Ekle</UiButton>
              <UiButton variant="secondary" size="sm" :icon="ArrowUpFromLine" :disabled="Number(data.cash) <= 0" @click="addCash('out')">Cüzdana aktar</UiButton>
            </div>
            <ul v-if="moves.length" class="mt-3 divide-y divide-line border-t border-line">
              <li v-for="m in showAllMoves ? moves : moves.slice(0, 4)" :key="m.id" class="flex items-center gap-3 py-2 text-sm">
                <span class="min-w-0 flex-1 truncate text-ink-2">{{ m.direction === 'in' ? 'Eklendi' : 'Cüzdana aktarıldı' }}<template v-if="m.note"> · {{ m.note }}</template></span>
                <span class="text-ink-3">{{ formatDate(m.date, { day: 'numeric', month: 'short' }) }}</span>
                <span class="w-24 text-right font-medium tabular">{{ m.direction === 'in' ? '+' : '−' }}{{ money(m.amount) }}</span>
              </li>
            </ul>
            <button v-if="moves.length > 4" type="button" class="mt-2 cursor-pointer text-sm text-ink-2 underline" @click="showAllMoves = !showAllMoves">
              {{ showAllMoves ? 'Daha az göster' : 'Tümünü göster' }}
            </button>
          </section>
        </aside>
      </div>
    </template>
  </div>

  <CashMoveComposer v-model:open="cashForm.open" :direction="cashForm.direction" :cash="data?.cash ?? '0'" @saved="load" />
  <TradeComposer v-model:open="trade.open" :asset="trade.asset" :side="trade.side" :cash="data?.cash ?? '0'" @saved="load" />
  <AssetDetail v-model:open="detail.open" :asset="detailAsset" @buy="buy" @sell="sell" @changed="load" />
  <GoalEditor v-model:open="goalForm.open" :goal="goalForm.goal" @saved="load" />
</template>
