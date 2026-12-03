<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { api, errorText } from '../../lib/api'
import { formatMoney, parseAmount } from '../../lib/format'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'
import UiSegmented from '../ui/UiSegmented.vue'

const formId = useId()
const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  direction: { type: String, default: 'in' },
  cash: { type: String, default: '0' },
})
const emit = defineEmits(['saved'])

const directions = [
  { value: 'in', label: 'Birikime ekle' },
  { value: 'out', label: 'Cüzdana aktar' },
]
const today = () => new Date().toLocaleDateString('sv-SE')
const form = reactive({ direction: 'in', amount: '', date: today(), note: '' })
const error = ref('')
const busy = ref(false)
const amount = computed(() => parseAmount(form.amount))

watch(open, (v) => {
  if (!v) return
  error.value = ''
  Object.assign(form, { direction: props.direction, amount: '', date: today(), note: '' })
})

async function save() {
  if (!amount.value) return (error.value = 'Geçerli bir tutar gir, örn. 10.000')
  if (form.date > today()) return (error.value = 'İleri tarihli kayıt eklenemez.')
  if (form.direction === 'out' && Number(amount.value) > Number(props.cash)) return (error.value = `Birikimde ${formatMoney(props.cash, 'TRY')} nakit var.`)
  busy.value = true
  error.value = ''
  try {
    await api('/savings/moves/', { method: 'POST', body: { ...form, amount: amount.value, note: form.note.trim() } })
    open.value = false
    toast(form.direction === 'in' ? 'Birikime eklendi' : 'Cüzdana aktarıldı', { tone: 'success' })
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="form.direction === 'in' ? 'Birikime para ekle' : 'Cüzdana aktar'" description="Cüzdanında “Birikim” satırında görünür.">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <UiSegmented v-model="form.direction" label="Yön" :options="directions" />
      <UiInput
        v-model="form.amount"
        label="Tutar"
        inputmode="decimal"
        placeholder="0,00"
        suffix="₺"
        class="text-lg font-semibold"
        :hint="form.direction === 'out' ? `Birikimdeki nakit: ${formatMoney(cash, 'TRY')}` : 'Örneğin yatırım hesabına attığın para.'"
        required
      />
      <UiInput v-model="form.date" label="Tarih" type="date" :max="today()" />
      <UiInput v-model="form.note" label="Not" placeholder="İsteğe bağlı" maxlength="200" />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <UiButton type="submit" :form="formId" block size="lg" :loading="busy" :disabled="!amount">
        {{ form.direction === 'in' ? 'Ekle' : 'Aktar' }}<template v-if="amount"> · {{ formatMoney(amount, 'TRY') }}</template>
      </UiButton>
    </template>
  </UiOverlay>
</template>
