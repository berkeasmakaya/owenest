<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { Check, RotateCcw, Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { formatDate, formatMoney, parseAmount } from '../../lib/format'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiIconButton from '../ui/UiIconButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'
import UiSegmented from '../ui/UiSegmented.vue'
import UiSelect from '../ui/UiSelect.vue'

const formId = useId()
const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  loan: { type: Object, default: null },
  defaultCurrency: { type: String, default: 'TRY' },
})
const emit = defineEmits(['saved'])

const directions = [
  { value: 'lent', label: 'Borç verdim' },
  { value: 'borrowed', label: 'Borç aldım' },
]
const currencies = ['TRY', 'EUR', 'USD', 'GBP'].map((c) => ({ value: c, label: c }))
const today = () => new Date().toLocaleDateString('sv-SE')
const form = reactive({})
const error = ref('')
const busy = ref(false)
const amount = computed(() => parseAmount(form.amount))
const editing = computed(() => !!props.loan)

watch(open, (v) => {
  if (!v) return
  error.value = ''
  const l = props.loan
  Object.assign(form, { direction: 'lent', person: '', amount: '', currency: props.defaultCurrency, date: today(), note: '' })
  if (l) Object.assign(form, { direction: l.direction, person: l.person, amount: l.amount.replace('.', ','), currency: l.currency, date: l.date, note: l.note })
})

async function request(method, body, message) {
  busy.value = true
  error.value = ''
  try {
    await api(editing.value ? `/ledger/loans/${props.loan.id}/` : '/ledger/loans/', { method, body })
    open.value = false
    toast(message, { tone: 'success' })
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}

function save() {
  if (!form.person.trim()) return (error.value = 'Kimin olduğunu yaz.')
  if (!amount.value) return (error.value = 'Geçerli bir tutar gir, örn. 500,00')
  if (form.date > today()) return (error.value = 'İleri tarihli kayıt eklenemez.')
  const body = { ...form, person: form.person.trim(), note: form.note.trim(), amount: amount.value }
  request(editing.value ? 'PATCH' : 'POST', body, editing.value ? 'Kayıt güncellendi' : 'Kaydedildi')
}
const settle = () => request('PATCH', { settled_on: today() }, 'Ödendi olarak işaretlendi')
const reopen = () => request('PATCH', { settled_on: null }, 'Yeniden açıldı')

async function remove() {
  if (!(await confirm({ title: 'Kayıt silinsin mi?', body: 'Bu işlem geri alınamaz.', action: 'Sil', danger: true }))) return
  try {
    await api(`/ledger/loans/${props.loan.id}/`, { method: 'DELETE' })
    open.value = false
    toast('Silindi')
    emit('saved')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="editing ? 'Alacak / borç' : 'Alacak veya borç ekle'" description="Gelir ve giderine eklenmez. Sadece sen görürsün.">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <p v-if="loan?.settled_on" class="rounded-xl bg-pos-soft px-3.5 py-2.5 text-sm text-pos">
        {{ formatDate(loan.settled_on, { day: 'numeric', month: 'long' }) }} tarihinde kapandı.
      </p>
      <UiSegmented v-model="form.direction" label="Yön" :options="directions" />
      <UiInput v-model="form.person" :label="form.direction === 'lent' ? 'Kime?' : 'Kimden?'" placeholder="Örn. Ahmet" maxlength="80" required />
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
      <UiInput v-model="form.date" label="Tarih" type="date" :max="today()" />
      <UiInput v-model="form.note" label="Not" placeholder="İsteğe bağlı" maxlength="200" />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <div class="flex flex-wrap gap-2">
        <UiIconButton v-if="editing" label="Sil" :icon="Trash2" class="text-neg hover:text-neg" @click="remove" />
        <template v-if="editing">
          <UiButton v-if="loan.settled_on" variant="secondary" :icon="RotateCcw" class="flex-1" :loading="busy" @click="reopen">Yeniden aç</UiButton>
          <UiButton v-else variant="secondary" :icon="Check" class="flex-1" :loading="busy" @click="settle">Ödendi</UiButton>
        </template>
        <UiButton type="submit" :form="formId" class="flex-1" size="lg" :loading="busy" :disabled="!amount">
          Kaydet<template v-if="amount && !editing"> · {{ formatMoney(amount, form.currency) }}</template>
        </UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
