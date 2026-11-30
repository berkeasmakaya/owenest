<script setup>
import { computed, ref } from 'vue'
import { formatMoney } from '../api'

const props = defineProps({
  transfer: { type: Object, required: true },
  meId: { type: Number, required: true },
  currency: { type: String, default: 'TRY' },
})
const emit = defineEmits(['settle'])

const iPay = computed(() => props.transfer.from.id === props.meId)
const iReceive = computed(() => props.transfer.to.id === props.meId)
const iban = computed(() => props.transfer.to.iban)
const copied = ref('')

const prettyIban = computed(() => iban.value?.replace(/(.{4})/g, '$1 ').trim())

async function copy(text, what) {
  await navigator.clipboard.writeText(text)
  copied.value = what
  setTimeout(() => (copied.value = ''), 1500)
}

function share() {
  const t = props.transfer
  navigator.share?.({
    title: 'OweNest ödeme',
    text: `${t.to.iban_holder || t.to.label}\n${iban.value}\nTutar: ${formatMoney(t.amount, props.currency)}`,
  })
}
</script>

<template>
  <div class="card space-y-3" :class="iPay && 'ring-amber-300'">
    <p>
      <b>{{ iPay ? 'Sen' : transfer.from.label }}</b>
      →
      <b>{{ iReceive ? 'sana' : transfer.to.label }}</b>
      <span class="float-right font-semibold" :class="iPay ? 'text-amber-600' : 'text-slate-700'">
        {{ formatMoney(transfer.amount, currency) }}
      </span>
    </p>

    <template v-if="iPay">
      <div v-if="iban" class="rounded-xl bg-slate-50 p-3">
        <p class="text-xs text-slate-500">{{ transfer.to.iban_holder || transfer.to.label }}</p>
        <p class="font-mono text-sm tracking-tight">{{ prettyIban }}</p>
      </div>
      <p v-else class="text-sm text-slate-500">{{ transfer.to.label }} henüz IBAN eklememiş.</p>
      <div class="grid grid-cols-3 gap-2 text-sm">
        <button v-if="iban" class="btn-ghost" @click="copy(iban, 'iban')">
          {{ copied === 'iban' ? 'Kopyalandı ✓' : 'IBAN' }}
        </button>
        <button class="btn-ghost" @click="copy(transfer.amount.replace('.', ','), 'amount')">
          {{ copied === 'amount' ? 'Kopyalandı ✓' : 'Tutar' }}
        </button>
        <button v-if="iban" class="btn-ghost" @click="share">Paylaş</button>
      </div>
      <button class="btn-primary w-full" @click="emit('settle', transfer)">Ödedim</button>
    </template>

    <button v-else-if="iReceive" class="btn-ghost w-full" @click="emit('settle', transfer)">Ödemeyi aldım</button>
  </div>
</template>
