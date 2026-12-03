<script setup>
import { reactive, ref, watch, useId } from 'vue'
import { api, errorText } from '../../lib/api'
import { parseAmount } from '../../lib/format'
import { expenseCategories } from '../../lib/ledgerCategories'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'

const formId = useId()

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  currency: { type: String, required: true },
  current: { type: Object, default: null },
  savingsTarget: { type: String, default: null },
})
const emit = defineEmits(['saved'])
const values = reactive({})
const error = ref('')
const busy = ref(false)
const symbol = (c) => ({ TRY: '₺', EUR: '€', USD: '$', GBP: '£' })[c] ?? c

watch(open, (v) => {
  if (!v) return
  error.value = ''
  const cats = Object.fromEntries((props.current?.categories ?? []).filter((c) => c.budget).map((c) => [c.category, c.budget]))
  values[''] = props.current?.budget ? String(props.current.budget).replace('.', ',') : ''
  for (const c of expenseCategories) values[c.value] = cats[c.value] ? String(cats[c.value]).replace('.', ',') : ''
  if (props.currency === 'TRY') values._savings = props.savingsTarget ? String(props.savingsTarget).replace('.', ',') : ''
  else delete values._savings
})

async function save() {
  const items = []
  for (const [category, text] of Object.entries(values)) {
    if (!String(text).trim()) continue
    const amount = parseAmount(text)
    if (!amount) return (error.value = 'Tutarları kontrol et, örn. 3.000')
    items.push({ category, amount })
  }
  busy.value = true
  try {
    await api('/ledger/budgets/', { method: 'PUT', body: { currency: props.currency, items } })
    open.value = false
    toast('Bütçe kaydedildi', { tone: 'success' })
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" title="Aylık bütçe" :description="`Her ay için geçerli limitler (${currency}). Boş bırakılan kategoride limit yok.`">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <UiInput v-model="values['']" label="Toplam aylık bütçe" inputmode="decimal" placeholder="Limit yok" :suffix="symbol(currency)" class="text-lg font-semibold" />
      <UiInput
        v-if="currency === 'TRY'"
        v-model="values._savings"
        label="Aylık birikim hedefi"
        inputmode="decimal"
        placeholder="Hedef yok"
        suffix="₺"
        hint="Limit değil: her ay birikime ayırmak istediğin tutar. Cüzdanda ilerlemesini görürsün."
      />
      <div>
        <p class="mb-2 text-sm font-medium text-ink-2">Kategori limitleri</p>
        <div class="divide-y divide-line rounded-xl border border-line">
          <label v-for="c in expenseCategories" :key="c.value" class="flex items-center gap-3 px-3 py-2">
            <component :is="c.icon" class="size-4 text-ink-3" aria-hidden="true" />
            <span class="flex-1 text-[15px]">{{ c.label }}</span>
            <input
              v-model="values[c.value]"
              inputmode="decimal"
              placeholder="—"
              :aria-label="`${c.label} aylık limiti`"
              class="h-10 w-32 rounded-lg border border-line bg-surface px-3 text-right outline-none tabular focus:border-brand focus:ring-3 focus:ring-brand-soft"
            />
          </label>
        </div>
      </div>
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <UiButton type="submit" :form="formId" block size="lg" :loading="busy">Bütçeyi kaydet</UiButton>
    </template>
  </UiOverlay>
</template>
