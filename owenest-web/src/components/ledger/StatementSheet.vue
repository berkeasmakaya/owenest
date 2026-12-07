<script setup>
import { computed, ref, watch, useId } from 'vue'
import { api, errorText } from '../../lib/api'
import { formatDate, formatMoney } from '../../lib/format'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'

// One card statement: when it was (or will be) paid.
const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({ statement: { type: Object, default: null } })

const formId = useId()
const today = () => new Date().toLocaleDateString('sv-SE')
const paidOn = ref('')
const busy = ref(false)
const error = ref('')
const s = computed(() => props.statement)
const long = (d) => formatDate(d, { day: 'numeric', month: 'long' })
const closed = computed(() => s.value && s.value.closing < today())
const paid = computed(() => s.value && s.value.paid_on <= today())

watch(open, (v) => {
  if (!v || !s.value) return
  error.value = ''
  paidOn.value = paid.value ? s.value.paid_on : today()
})

async function save(reset = false) {
  if (!reset && (paidOn.value < s.value.closing || paidOn.value > today())) return (error.value = `Kesim günü (${long(s.value.closing)}) ile bugün arasında bir gün seç.`)
  busy.value = true
  error.value = ''
  try {
    await api(`/ledger/cards/${s.value.id}/paid/`, { method: 'PUT', body: { closing: s.value.closing, paid_on: reset ? null : paidOn.value } })
    open.value = false
    toast(reset ? 'Son ödeme gününe alındı' : 'Ödeme tarihi kaydedildi', { tone: 'success' })
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay v-if="s" v-model:open="open" :title="`${s.name} ekstresi`" :description="`${long(s.closing)} kesimli, ${s.count} harcama.`">
    <dl class="divide-y divide-line rounded-xl border border-line text-[15px]">
      <div class="flex justify-between gap-3 px-4 py-3"><dt class="text-ink-2">Tutar</dt><dd class="font-semibold tabular">{{ formatMoney(s.amount, s.currency) }}</dd></div>
      <div class="flex justify-between gap-3 px-4 py-3"><dt class="text-ink-2">Hesap kesim</dt><dd>{{ long(s.closing) }}</dd></div>
      <div class="flex justify-between gap-3 px-4 py-3"><dt class="text-ink-2">Son ödeme</dt><dd>{{ long(s.due) }}</dd></div>
      <div v-if="paid" class="flex justify-between gap-3 px-4 py-3"><dt class="text-ink-2">Ödendi</dt><dd>{{ long(s.paid_on) }}</dd></div>
    </dl>

    <p v-if="!closed" class="mt-4 text-sm text-ink-2">Bu dönem henüz kapanmadı. {{ long(s.closing) }} tarihinde ekstre kesilince ödeme tarihini girebilirsin.</p>
    <form v-else :id="formId" class="mt-5 space-y-3" @submit.prevent="save()">
      <UiInput v-model="paidOn" label="Ödediğin gün" type="date" :min="s.closing" :max="today()" hint="Tutarın tamamı bu gün cüzdanından düşer." />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>

    <template v-if="closed" #footer>
      <div class="flex gap-2">
        <UiButton v-if="s.custom" variant="secondary" :loading="busy" @click="save(true)">Son ödeme gününe al</UiButton>
        <UiButton type="submit" :form="formId" class="flex-1" size="lg" :loading="busy">{{ paid ? 'Tarihi kaydet' : 'Ödedim' }}</UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
