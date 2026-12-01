<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { formatMoney, parseAmount } from '../../lib/format'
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
})
const emit = defineEmits(['saved'])

const kinds = [
  { value: 'expense', label: 'Gider' },
  { value: 'income', label: 'Gelir' },
]
const currencies = ['TRY', 'EUR', 'USD', 'GBP'].map((c) => ({ value: c, label: c }))
const form = reactive({ kind: 'expense', amount: '', category: 'grocery', date: '', currency: 'TRY', note: '' })
const error = ref('')
const busy = ref(false)
const options = computed(() => (form.kind === 'income' ? incomeCategories : expenseCategories))
const amount = computed(() => parseAmount(form.amount))

watch(open, (v) => {
  if (!v) return
  error.value = ''
  const t = props.transaction
  Object.assign(
    form,
    t
      ? { kind: t.kind, amount: t.amount.replace('.', ','), category: t.category, date: t.date, currency: t.currency, note: t.note }
      : { kind: 'expense', amount: '', category: 'grocery', date: props.defaultDate, currency: props.defaultCurrency, note: '' },
  )
})
watch(
  () => form.kind,
  (kind) => {
    if (!options.value.some((c) => c.value === form.category)) form.category = kind === 'income' ? 'salary' : 'grocery'
  },
)

async function save() {
  if (!amount.value) return (error.value = 'Geçerli bir tutar gir, örn. 250,00')
  busy.value = true
  error.value = ''
  const body = { ...form, amount: amount.value, note: form.note.trim() }
  try {
    if (props.transaction) await api(`/ledger/transactions/${props.transaction.id}/`, { method: 'PUT', body })
    else await api('/ledger/transactions/', { method: 'POST', body })
    open.value = false
    toast(props.transaction ? 'Kayıt güncellendi' : 'Kaydedildi', { tone: 'success' })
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
  <UiOverlay v-model:open="open" :title="transaction ? 'Kaydı düzenle' : 'Kayıt ekle'" description="Sadece sen görürsün.">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <UiSegmented v-model="form.kind" label="Tür" :options="kinds" />
      <div class="grid grid-cols-[minmax(0,1fr)_7rem] gap-3">
        <UiInput
          v-model="form.amount"
          label="Tutar"
          inputmode="decimal"
          placeholder="0,00"
          class="text-lg font-semibold"
          :error="form.amount && !amount ? 'Geçerli bir tutar gir, örn. 1.250,50' : ''"
          required
        />
        <UiSelect v-model="form.currency" label="Para birimi" :options="currencies" />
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
      <UiInput v-model="form.date" label="Tarih" type="date" />
      <UiInput v-model="form.note" label="Not" placeholder="İsteğe bağlı" maxlength="200" />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <div class="flex gap-2">
        <UiButton v-if="transaction" variant="ghost" :icon="Trash2" class="text-neg hover:text-neg" @click="remove">Sil</UiButton>
        <UiButton type="submit" :form="formId" class="flex-1" size="lg" :loading="busy" :disabled="!amount">
          Kaydet<template v-if="amount"> · {{ formatMoney(amount, form.currency) }}</template>
        </UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
