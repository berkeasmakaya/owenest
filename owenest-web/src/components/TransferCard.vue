<script setup>
import { copyText } from '../lib/clipboard'
import { computed, ref } from 'vue'
import { ArrowRight, BellRing, Check, Copy, Share2 } from '@lucide/vue'
import { formatIban, formatMoney } from '../lib/format'
import { toast } from '../composables/useToast'
import UiAvatar from './ui/UiAvatar.vue'
import UiButton from './ui/UiButton.vue'
import UiMoney from './ui/UiMoney.vue'

const props = defineProps({
  transfer: { type: Object, required: true },
  meId: { type: Number, required: true },
  currency: { type: String, default: 'TRY' },
})
const emit = defineEmits(['settle', 'remind'])

const iPay = computed(() => props.transfer.from.id === props.meId)
const iReceive = computed(() => props.transfer.to.id === props.meId)
const iban = computed(() => props.transfer.to.iban)
const copied = ref('')
const canShare = typeof navigator.share === 'function'

async function copy(text, what) {
  try {
    await copyText(text)
    copied.value = what
    setTimeout(() => (copied.value = ''), 1600)
  } catch {
    toast('Kopyalanamadı, elle seçip kopyala.', { tone: 'error' })
  }
}

function share() {
  const t = props.transfer
  navigator
    .share({ title: 'OweNest ödeme', text: `${t.to.iban_holder || t.to.label}\n${iban.value}\n${formatMoney(t.amount, props.currency)}` })
    .catch(() => {})
}
</script>

<template>
  <article class="rounded-2xl border bg-surface p-4" :class="iPay ? 'border-neg/30' : 'border-line'">
    <div class="flex items-center gap-2.5">
      <UiAvatar :name="transfer.from.label" :seed="transfer.from.id" size="sm" />
      <span class="truncate text-[15px] font-medium">{{ iPay ? 'Sen' : transfer.from.label }}</span>
      <ArrowRight class="size-4 shrink-0 text-ink-3" aria-label="ödeyecek" />
      <UiAvatar :name="transfer.to.label" :seed="transfer.to.id" size="sm" />
      <span class="min-w-0 flex-1 truncate text-[15px] font-medium">{{ iReceive ? 'Sen' : transfer.to.label }}</span>
      <UiMoney :value="transfer.amount" :currency="currency" class="text-[17px] font-semibold" :class="iPay && 'text-neg'" />
    </div>

    <template v-if="iPay">
      <div v-if="iban" class="mt-3 rounded-xl bg-surface-2 px-3.5 py-2.5">
        <p class="text-xs text-ink-3">{{ transfer.to.iban_holder || transfer.to.label }}</p>
        <p class="tabular text-[15px] font-medium tracking-wide break-all">{{ formatIban(iban) }}</p>
      </div>
      <p v-else class="mt-3 text-sm text-ink-3">{{ transfer.to.label }} henüz IBAN eklememiş.</p>
      <div class="mt-3 flex flex-wrap gap-2">
        <UiButton v-if="iban" variant="secondary" size="sm" :icon="copied === 'iban' ? Check : Copy" @click="copy(iban, 'iban')">
          {{ copied === 'iban' ? 'Kopyalandı' : 'IBAN' }}
        </UiButton>
        <UiButton variant="secondary" size="sm" :icon="copied === 'amount' ? Check : Copy" @click="copy(transfer.amount.replace('.', ','), 'amount')">
          {{ copied === 'amount' ? 'Kopyalandı' : 'Tutar' }}
        </UiButton>
        <UiButton v-if="iban && canShare" variant="secondary" size="sm" :icon="Share2" @click="share">Paylaş</UiButton>
      </div>
      <UiButton block class="mt-3" @click="emit('settle', transfer)">Ödedim olarak işaretle</UiButton>
    </template>
    <div v-else-if="iReceive" class="mt-3 flex justify-end gap-2">
      <UiButton variant="ghost" size="sm" :icon="BellRing" @click="emit('remind', transfer)">Hatırlat</UiButton>
      <UiButton variant="secondary" size="sm" @click="emit('settle', transfer)">Ödemeyi aldım</UiButton>
    </div>
  </article>
</template>
