<script setup>
import { copyText } from '../../lib/clipboard'
import { computed, reactive, ref, watch, useId } from 'vue'
import { ArrowRight, Check, Copy } from '@lucide/vue'
import { api, errorText, newIdempotencyKey } from '../../lib/api'
import { formatIban, formatMoney, parseAmount } from '../../lib/format'
import { toast } from '../../composables/useToast'
import UiAvatar from '../ui/UiAvatar.vue'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'

const formId = useId()

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  transfer: { type: Object, default: null },
  nest: { type: Object, required: true },
  meId: { type: Number, required: true },
})
const emit = defineEmits(['saved'])

const form = reactive({ amount: '', note: '' })
const error = ref('')
const busy = ref(false)
const copied = ref(false)
let key = newIdempotencyKey()

const iPay = computed(() => props.transfer?.from.id === props.meId)
const amount = computed(() => parseAmount(form.amount))
const partial = computed(() => amount.value && props.transfer && Number(amount.value) < Number(props.transfer.amount))
const tooMuch = computed(() => amount.value && props.transfer && Number(amount.value) > Number(props.transfer.amount))

watch(open, (value) => {
  if (!value || !props.transfer) return
  Object.assign(form, { amount: props.transfer.amount.replace('.', ','), note: '' })
  error.value = ''
  key = newIdempotencyKey()
})

async function copyIban() {
  try {
    await copyText(props.transfer.to.iban)
    copied.value = true
    setTimeout(() => (copied.value = false), 1600)
  } catch {
    toast('Kopyalanamadı, IBAN’ı elle seç.', { tone: 'error' })
  }
}

async function save() {
  if (!amount.value) return (error.value = 'Geçerli bir tutar gir.')
  busy.value = true
  error.value = ''
  try {
    await api(`/nests/${props.nest.id}/settlements/`, {
      method: 'POST',
      headers: { 'Idempotency-Key': key },
      body: { from_user: props.transfer.from.id, to_user: props.transfer.to.id, amount: amount.value, note: form.note.trim() },
    })
    open.value = false
    toast(partial.value ? 'Kısmi ödeme kaydedildi' : 'Ödeme kaydedildi, hesap kapandı', { tone: 'success' })
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="iPay ? 'Ödemeni kaydet' : 'Gelen ödemeyi kaydet'" description="Para bankadan gönderildikten sonra kaydet; bakiye buna göre güncellenir.">
    <form v-if="transfer" :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <div class="flex items-center gap-3 rounded-xl bg-surface-2 p-3.5">
        <UiAvatar :name="transfer.from.label" :seed="transfer.from.id" />
        <span class="font-medium">{{ iPay ? 'Sen' : transfer.from.label }}</span>
        <ArrowRight class="size-4 text-ink-3" aria-label="ödüyor" />
        <UiAvatar :name="transfer.to.label" :seed="transfer.to.id" />
        <span class="min-w-0 flex-1 truncate font-medium">{{ transfer.to.id === meId ? 'Sen' : transfer.to.label }}</span>
      </div>

      <div v-if="iPay && transfer.to.iban" class="flex items-center gap-3 rounded-xl border border-line px-3.5 py-2.5">
        <div class="min-w-0 flex-1">
          <p class="text-xs text-ink-3">{{ transfer.to.iban_holder || transfer.to.label }}</p>
          <p class="text-[15px] font-medium tracking-wide break-all tabular">{{ formatIban(transfer.to.iban) }}</p>
        </div>
        <UiButton variant="secondary" size="sm" :icon="copied ? Check : Copy" @click="copyIban">{{ copied ? 'Kopyalandı' : 'Kopyala' }}</UiButton>
      </div>

      <UiInput
        v-model="form.amount"
        label="Ödenen tutar"
        inputmode="decimal"
        :suffix="nest.currency"
        :hint="partial ? `Kısmi ödeme; kalan ${formatMoney(Number(transfer.amount) - Number(amount), nest.currency)} borç olarak kalır.` : `Toplam borç ${formatMoney(transfer.amount, nest.currency)}.`"
        :error="tooMuch ? 'Borçtan fazla ödeme kaydedilemez.' : ''"
        class="text-lg font-semibold"
      />
      <UiInput v-model="form.note" label="Not" placeholder="İsteğe bağlı, örn. FAST ile gönderildi" maxlength="200" />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <UiButton type="submit" :form="formId" block size="lg" :loading="busy" :disabled="!amount || tooMuch">
        {{ iPay ? 'Ödedim' : 'Ödemeyi aldım' }}<template v-if="amount"> · {{ formatMoney(amount, nest.currency) }}</template>
      </UiButton>
    </template>
  </UiOverlay>
</template>
