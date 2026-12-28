<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { dayWithSuffix, formatMoney, parseAmount } from '../../lib/format'
import { expenseCategories, incomeCategories } from '../../lib/ledgerCategories'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'
import UiSegmented from '../ui/UiSegmented.vue'
import UiSelect from '../ui/UiSelect.vue'

const formId = useId()

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  transaction: { type: Object, default: null },
  defaultDate: { type: String, required: true },
  defaultCurrency: { type: String, default: 'TRY' },
  cards: { type: Array, default: () => [] },
  defaultPay: { type: String, default: '' },
})
const emit = defineEmits(['saved'])

const kinds = [
  { value: 'expense', label: 'Gider' },
  { value: 'income', label: 'Gelir' },
]
const currencies = ['TRY', 'EUR', 'USD', 'GBP'].map((c) => ({ value: c, label: c }))
const counts = [2, 3, 4, 5, 6, 9, 10, 12, 18, 24, 36].map((n) => ({ value: n, label: `${n} taksit` }))
const PAY_KEY = 'owenest.pay-with'
function lastPay() {
  try {
    const v = props.defaultPay || localStorage.getItem(PAY_KEY)
    return props.cards.some((c) => String(c.id) === v) ? v : 'cash'
  } catch {
    return 'cash'
  }
}
const blank = () => ({ kind: 'expense', repeat: 'once', title: '', amount: '', count: 6, category: 'grocery', date: props.defaultDate, currency: props.defaultCurrency, note: '', pay: lastPay() })
const form = reactive(blank())
const error = ref('')
const busy = ref(false)

const iso = (d) => d.toLocaleDateString('sv-SE')
const today = () => iso(new Date())
const yearAhead = () => iso(new Date(Date.now() + 365 * 864e5))

const editing = computed(() => !!props.transaction)
const options = computed(() => (form.kind === 'income' ? incomeCategories : expenseCategories))
const repeats = computed(() => [
  { value: 'once', label: 'Tek sefer' },
  { value: 'monthly', label: 'Her ay' },
  ...(form.kind === 'expense' ? [{ value: 'installment', label: 'Taksitli' }] : []),
])
const amount = computed(() => parseAmount(form.amount))
// Pay with: only shown once the user has a card.
const payOptions = computed(() => [{ value: 'cash', label: 'Nakit' }, ...props.cards.map((c) => ({ value: String(c.id), label: c.name }))])
const showPay = computed(() => form.kind === 'expense' && props.cards.length > 0)
const payCard = computed(() => (showPay.value && form.pay !== 'cash' ? props.cards.find((c) => String(c.id) === form.pay) : null))
const payHint = computed(() => {
  const c = payCard.value
  if (!c) return ''
  return `Gider olarak harcama gününde sayılır. Cüzdanından ${c.name} ekstresi ödenince düşer.`
})
const installment = computed(() => form.repeat === 'installment')
const perMonth = computed(() => (amount.value && installment.value ? (Math.floor((Number(amount.value) * 100) / form.count) / 100).toFixed(2) : null))
const day = computed(() => Number(form.date?.slice(8, 10)) || 1)
const maxDate = computed(() => (form.repeat === 'once' ? today() : yearAhead()))
const dateLabel = computed(() => ({ once: 'Tarih', monthly: 'İlk kayıt', installment: 'İlk taksit' })[form.repeat])
const dateHint = computed(() => {
  if (form.repeat === 'once') return ''
  const short = day.value > 28 ? ', kısa aylarda son gün' : ''
  return `Her ayın ${dayWithSuffix(day.value)} eklenir${short}. Geçmiş aylar hemen eklenir.`
})

watch(open, (v) => {
  if (!v) return
  error.value = ''
  const t = props.transaction
  Object.assign(
    form,
    blank(),
    t && { kind: t.kind, title: t.title, amount: t.amount.replace('.', ','), category: t.category, date: t.date, currency: t.currency, note: t.note, pay: t.card ? String(t.card) : 'cash' },
  )
})
watch(
  () => form.kind,
  (kind) => {
    if (!options.value.some((c) => c.value === form.category)) form.category = kind === 'income' ? 'salary' : 'grocery'
    if (kind === 'income' && form.repeat === 'installment') form.repeat = 'once'
  },
)

// A card fixes the currency.
watch(payCard, (c) => c && (form.currency = c.currency))

async function save() {
  if (!amount.value) return (error.value = 'Geçerli bir tutar gir, örn. 250,00')
  if (form.date > maxDate.value) return (error.value = form.repeat === 'once' ? 'İleri tarihli kayıt eklenemez.' : 'Başlangıç en fazla bir yıl sonra olabilir.')
  const card = payCard.value
  if (card && card.currency !== form.currency) return (error.value = `${card.name} kartı ${card.currency} ile çalışıyor.`)
  busy.value = true
  error.value = ''
  const common = { kind: form.kind, title: form.title.trim(), amount: amount.value, category: form.category, currency: form.currency, card: card?.id ?? null }
  if (showPay.value) {
    try {
      localStorage.setItem(PAY_KEY, form.pay)
    } catch {
      /* private mode */
    }
  }
  try {
    if (editing.value) {
      await api(`/ledger/transactions/${props.transaction.id}/`, { method: 'PUT', body: { ...common, date: form.date, note: form.note.trim() } })
    } else if (form.repeat === 'once') {
      await api('/ledger/transactions/', { method: 'POST', body: { ...common, date: form.date, note: form.note.trim() } })
    } else {
      await api('/ledger/plans/', { method: 'POST', body: { ...common, start_date: form.date, count: installment.value ? form.count : null } })
    }
    open.value = false
    toast(editing.value ? 'Kayıt güncellendi' : { once: 'Kaydedildi', monthly: 'Her ay otomatik eklenecek', installment: 'Taksitli kayıt oluşturuldu' }[form.repeat], { tone: 'success' })
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}

async function remove() {
  if (!(await confirm({ title: 'Kayıt silinsin mi?', body: 'Bu işlem geri alınamaz.', action: 'Sil', danger: true }))) return
  try {
    await api(`/ledger/transactions/${props.transaction.id}/`, { method: 'DELETE' })
    open.value = false
    toast('Silindi')
    emit('saved')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="editing ? 'Kaydı düzenle' : 'Kayıt ekle'" description="Sadece sen görürsün.">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <UiSegmented v-model="form.kind" label="Tür" :options="kinds" />
      <UiInput v-model="form.title" label="Ne için?" placeholder="Örn. USB hub, maaş, internet" maxlength="120" />
      <div class="grid grid-cols-[minmax(0,1fr)_7rem] gap-3">
        <UiInput
          v-model="form.amount"
          :label="installment ? 'Toplam tutar' : 'Tutar'"
          inputmode="decimal"
          placeholder="0,00"
          class="text-lg font-semibold"
          :error="form.amount && !amount ? 'Geçerli bir tutar gir, örn. 1.250,50' : ''"
          required
        />
        <UiSelect v-model="form.currency" label="Para birimi" :options="currencies" />
      </div>
      <div v-if="showPay">
        <UiSegmented v-if="payOptions.length <= 3" v-model="form.pay" label="Nasıl ödedin?" :options="payOptions" />
        <UiSelect v-else v-model="form.pay" label="Nasıl ödedin?" :options="payOptions" />
        <p v-if="payHint" class="mt-1.5 text-sm text-ink-3">{{ payHint }}</p>
      </div>
      <div v-if="!editing" class="space-y-3">
        <UiSegmented v-model="form.repeat" label="Sıklık" :options="repeats" />
        <div v-if="installment" class="grid grid-cols-[9rem_minmax(0,1fr)] items-end gap-3">
          <UiSelect v-model="form.count" label="Taksit sayısı" :options="counts" />
          <p class="pb-3 text-sm text-ink-2">
            <template v-if="perMonth">Ayda <span class="font-semibold text-ink tabular">{{ formatMoney(perMonth, form.currency) }}</span></template>
            <template v-else>Toplamı yaz, aylığa bölelim.</template>
          </p>
        </div>
      </div>
      <div>
        <p class="mb-1.5 text-sm font-medium text-ink-2">Kategori</p>
        <div class="flex flex-wrap gap-2" role="radiogroup" aria-label="Kategori">
          <button
            v-for="c in options"
            :key="c.value"
            type="button"
            role="radio"
            :aria-checked="form.category === c.value"
            class="press flex h-10 cursor-pointer items-center gap-1.5 rounded-full border px-3.5 text-sm transition-colors"
            :class="form.category === c.value ? 'border-brand bg-brand-soft text-ink' : 'border-line text-ink-2 hover:border-ink-3'"
            @click="form.category = c.value"
          >
            <component :is="c.icon" class="size-4" aria-hidden="true" />{{ c.label }}
          </button>
        </div>
      </div>
      <UiInput v-model="form.date" :label="dateLabel" type="date" :max="maxDate" :hint="dateHint" />
      <UiInput v-if="form.repeat === 'once'" v-model="form.note" label="Not" placeholder="İsteğe bağlı" maxlength="200" />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <div class="flex gap-2">
        <UiButton v-if="editing" variant="ghost" :icon="Trash2" class="text-neg hover:text-neg" @click="remove">Sil</UiButton>
        <UiButton type="submit" :form="formId" class="flex-1" size="lg" :loading="busy" :disabled="!amount">
          Kaydet<template v-if="amount"> · <template v-if="installment">{{ form.count }} × {{ formatMoney(perMonth, form.currency) }}</template><template v-else>{{ formatMoney(amount, form.currency) }}{{ form.repeat === 'monthly' ? ' / ay' : '' }}</template></template>
        </UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
