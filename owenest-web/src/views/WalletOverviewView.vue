<script setup>
import { computed, onMounted, reactive, ref, watch, useId } from 'vue'
import { CreditCard, Pencil, Plus } from '@lucide/vue'
import { api, errorText } from '../lib/api'
import { dayWithSuffix, formatDate, formatMoney, parseAmount } from '../lib/format'
import { onSync } from '../lib/sync'
import { useBreakpoint } from '../composables/useBreakpoint'
import { toast } from '../composables/useToast'
import PageHeader from '../components/PageHeader.vue'
import BalanceLine from '../components/ledger/BalanceLine.vue'
import CardEditor from '../components/ledger/CardEditor.vue'
import CategoryBars from '../components/ledger/CategoryBars.vue'
import MonthBars from '../components/ledger/MonthBars.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiInput from '../components/ui/UiInput.vue'
import UiOverlay from '../components/ui/UiOverlay.vue'
import UiSegmented from '../components/ui/UiSegmented.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const { isDesktop } = useBreakpoint()
const currency = ref('TRY')
const data = ref(null)
const savings = ref(null)
const error = ref('')
const money = (v) => formatMoney(v, currency.value)

const months = computed(() => data.value?.months.map((m) => m.month) ?? [])
const flows = computed(() => [
  { label: 'Giren', color: 'var(--pos)', values: data.value?.months.map((m) => m.in) ?? [] },
  { label: 'Çıkan', color: 'var(--neg)', values: data.value?.months.map((m) => m.out) ?? [] },
])
const spending = computed(() => [{ label: 'Harcama', color: 'var(--series-own)', values: data.value?.months.map((m) => m.spent) ?? [] }])
const categories = computed(() => data.value?.categories ?? [])
const savingsTotal = computed(() => (currency.value === 'TRY' && savings.value ? Number(savings.value.total) : 0))
const worth = computed(() => {
  if (!data.value) return 0
  return Number(data.value.balance) + savingsTotal.value + Number(data.value.debts.credit) - Number(data.value.debts.debt) - Number(data.value.card_debt)
})
const cardEditor = ref({ open: false, card: null })
const openCard = (card = null) => (cardEditor.value = { open: true, card })
const dayLabel = (n) => `ayın ${dayWithSuffix(n)}`

const averages = computed(() => {
  const rows = data.value?.months.filter((m) => Number(m.in) || Number(m.out)) ?? []
  if (!rows.length) return null
  const avg = (key) => rows.reduce((t, m) => t + Number(m[key]), 0) / rows.length
  return { income: avg('income'), spent: avg('spent'), count: rows.length }
})

async function load() {
  error.value = ''
  try {
    const [w, s] = await Promise.all([api(`/ledger/wallet/?currency=${currency.value}`), api('/savings/summary/').catch(() => null)])
    data.value = w
    savings.value = s
  } catch (err) {
    error.value = errorText(err)
  }
}
watch(currency, load)
onMounted(load)
onSync(load)

// Opening balance
const formId = useId()
const editing = ref(false)
const form = reactive({ amount: '', date: '', negative: false })
const today = () => new Date().toLocaleDateString('sv-SE')
const busy = ref(false)
function openEditor() {
  const o = data.value?.opening
  const value = o ? Number(o.amount) : 0
  Object.assign(form, { amount: o ? Math.abs(value).toFixed(2).replace('.', ',') : '', date: o?.date ?? today(), negative: value < 0 })
  editing.value = true
}
async function saveOpening(remove = false) {
  const negative = form.negative
  const amount = remove ? null : parseAmount(form.amount)
  if (!remove && !amount) return toast('Geçerli bir tutar gir.', { tone: 'error' })
  if (!remove && form.date > today()) return toast('İleri tarih seçilemez.', { tone: 'error' })
  busy.value = true
  try {
    await api('/ledger/opening/', { method: 'PUT', body: { currency: currency.value, amount: amount && negative ? `-${amount}` : amount, date: form.date } })
    editing.value = false
    toast(remove ? 'Başlangıç bakiyesi kaldırıldı' : 'Başlangıç bakiyesi kaydedildi', { tone: 'success' })
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PageHeader title="Genel durum" :subtitle="isDesktop ? 'Paran, birikimin, alacak-borcun ve son 12 ay.' : ''" back="/ledger" />

  <div class="space-y-5 px-4 pb-28 lg:space-y-6 lg:px-10 lg:pb-12">
    <UiSegmented v-if="data?.currencies.length > 1" v-model="currency" label="Para birimi" :options="data.currencies.map((c) => ({ value: c, label: c }))" />

    <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-4 py-3 text-sm text-neg">{{ error }} <button type="button" class="font-medium underline" @click="load">Tekrar dene</button></p>

    <template v-if="!data && !error">
      <UiSkeleton class="h-48" />
      <UiSkeleton class="h-56" />
    </template>

    <template v-else-if="data">
      <section aria-label="Net durum" class="rounded-2xl border border-line bg-surface p-5 shadow-1 lg:p-6">
        <p class="text-sm text-ink-2">Net varlığın</p>
        <p class="mt-1 text-[30px] leading-9 font-semibold tracking-tight tabular lg:text-4xl lg:leading-11" :class="worth < 0 && 'text-neg'">
          {{ worth < 0 ? '−' : '' }}{{ money(Math.abs(worth)) }}
        </p>
        <p class="mt-1 text-sm text-ink-3">Cüzdan + birikim + alacak − borç{{ data.cards.length ? ' − kart borcu' : '' }}</p>

        <dl class="mt-5 divide-y divide-line border-t border-line text-[15px]">
          <div class="flex items-center gap-3 py-3">
            <dt class="min-w-0 flex-1">
              <span class="block">Cüzdandaki para</span>
              <span class="block text-sm text-ink-3">
                {{ data.opening ? `${formatDate(data.opening.date, { day: 'numeric', month: 'long', year: 'numeric' })} itibarıyla ${money(data.opening.amount)} ile başladı` : 'Başlangıç bakiyesi yok, sadece kayıtlardan hesaplanıyor' }}
              </span>
            </dt>
            <dd class="font-semibold tabular" :class="Number(data.balance) < 0 && 'text-neg'">{{ Number(data.balance) < 0 ? '−' : '' }}{{ money(Math.abs(Number(data.balance))) }}</dd>
            <button type="button" class="-mr-2 grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-ink" aria-label="Başlangıç bakiyesini düzenle" @click="openEditor">
              <Pencil class="size-4" aria-hidden="true" />
            </button>
          </div>
          <RouterLink v-if="currency === 'TRY' && savings" to="/birikim" class="flex items-center gap-3 py-3 hover:text-ink">
            <dt class="flex-1">Birikim ve yatırımlar</dt>
            <dd class="font-semibold tabular">{{ money(savingsTotal) }}</dd>
          </RouterLink>
          <div class="flex items-center gap-3 py-3">
            <dt class="flex-1">Alacakların</dt>
            <dd class="font-semibold tabular" :class="Number(data.debts.credit) && 'text-pos'">+{{ money(data.debts.credit) }}</dd>
          </div>
          <div class="flex items-center gap-3 py-3">
            <dt class="flex-1">Borçların</dt>
            <dd class="font-semibold tabular" :class="Number(data.debts.debt) && 'text-neg'">−{{ money(data.debts.debt) }}</dd>
          </div>
          <div v-if="data.cards.length" class="flex items-center gap-3 py-3">
            <dt class="flex-1">Kart borcun</dt>
            <dd class="font-semibold tabular" :class="Number(data.card_debt) && 'text-neg'">−{{ money(data.card_debt) }}</dd>
          </div>
        </dl>
        <button
          v-if="!data.opening"
          type="button"
          class="mt-3 w-full cursor-pointer rounded-xl bg-brand-soft px-4 py-3 text-left text-sm text-ink-2"
          @click="openEditor"
        >
          <span class="font-medium text-brand">Başlangıç bakiyeni gir.</span> Bugün hesabında ne kadar olduğunu yazarsan cüzdan gerçek paranı gösterir.
        </button>
      </section>

      <section aria-label="Kredi kartları" class="rounded-2xl border border-line bg-surface p-5 shadow-1 lg:p-6">
        <div class="flex items-start justify-between gap-4">
          <div>
            <h2 class="text-[15px] font-semibold">Kredi kartların</h2>
            <p class="text-sm text-ink-3">Kartla yaptığın harcama gider olarak hemen sayılır, cüzdanından ekstreyi ödediğinde düşer. Böylece cüzdan bankandaki parayla tutar.</p>
          </div>
          <UiButton variant="secondary" size="sm" :icon="Plus" @click="openCard()">Kart ekle</UiButton>
        </div>
        <ul v-if="data.cards.length" class="mt-4 divide-y divide-line overflow-hidden rounded-xl border border-line">
          <li v-for="c in data.cards" :key="c.id">
            <RouterLink :to="`/ledger/kart/${c.id}`" class="flex w-full cursor-pointer items-center gap-3 px-4 py-3 text-left hover:bg-surface-2">
              <span class="grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2"><CreditCard class="size-[18px]" aria-hidden="true" /></span>
              <span class="min-w-0 flex-1">
                <span class="block truncate font-medium">{{ c.name }}</span>
                <span class="block truncate text-sm text-ink-3">Kesim {{ dayLabel(c.statement_day) }}, son ödeme {{ dayLabel(c.due_day) }}</span>
              </span>
              <span class="font-semibold tabular" :class="Number(c.debt) && 'text-neg'">{{ money(c.debt) }}</span>
            </RouterLink>
          </li>
        </ul>
      </section>

      <div class="grid gap-5 lg:grid-cols-2 lg:gap-6">
        <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
          <h2 class="text-[15px] font-semibold">Cüzdan bakiyesi</h2>
          <p class="mb-3 text-sm text-ink-3">Her ayın sonunda elindeki para</p>
          <BalanceLine :months="months" :values="data.months.map((m) => m.balance)" :currency="currency" />
        </section>
        <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
          <h2 class="text-[15px] font-semibold">Giren ve çıkan</h2>
          <p class="mb-3 text-sm text-ink-3">Gelirler, ödemeler, birikim aktarımları dahil</p>
          <MonthBars :months="months" :series="flows" :currency="currency" label="Aylara göre giren ve çıkan para" />
        </section>
        <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
          <h2 class="text-[15px] font-semibold">Aylık harcama</h2>
          <p class="mb-3 text-sm text-ink-3">
            <template v-if="averages">Ortalama gelir {{ money(averages.income) }}, ortalama harcama {{ money(averages.spent) }}</template>
            <template v-else>Kendi giderlerin ve grup payların</template>
          </p>
          <MonthBars :months="months" :series="spending" :currency="currency" label="Aylara göre harcama" />
        </section>
        <section class="rounded-2xl border border-line bg-surface p-5 shadow-1">
          <h2 class="mb-3 text-[15px] font-semibold">Son 12 ayda kategoriler</h2>
          <CategoryBars v-if="categories.length" :categories="categories" :currency="currency" />
          <p v-else class="text-sm text-ink-3">Henüz harcama yok.</p>
        </section>
      </div>
    </template>
  </div>

  <CardEditor v-model:open="cardEditor.open" :card="cardEditor.card" />
  <UiOverlay v-model:open="editing" title="Başlangıç bakiyesi" description="Seçtiğin günün başında hesabında olan para. Sonraki her hareket bunun üstüne eklenir.">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="saveOpening()">
      <UiInput v-model="form.amount" label="Tutar" inputmode="decimal" placeholder="0,00" :suffix="currency === 'TRY' ? '₺' : currency" class="text-lg font-semibold" />
      <label class="flex cursor-pointer items-center gap-2.5 text-[15px] text-ink-2">
        <input v-model="form.negative" type="checkbox" class="size-4 accent-[var(--brand)]" />Hesabım ekside (borçluyum)
      </label>
      <UiInput v-model="form.date" label="Tarih" type="date" :max="today()" />
    </form>
    <template #footer>
      <div class="flex gap-2">
        <UiButton v-if="data?.opening" variant="secondary" :loading="busy" @click="saveOpening(true)">Kaldır</UiButton>
        <UiButton type="submit" :form="formId" class="flex-1" size="lg" :loading="busy">Kaydet</UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
