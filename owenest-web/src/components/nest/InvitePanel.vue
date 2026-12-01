<script setup>
import { copyText } from '../../lib/clipboard'
import { computed, ref } from 'vue'
import { renderSVG } from 'uqr'
import { Check, Link, QrCode, RefreshCw, Share2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'

const props = defineProps({
  nest: { type: Object, required: true },
  isOwner: Boolean,
})
const emit = defineEmits(['rotated'])
const showQr = ref(false)
const copied = ref(false)
const canShare = typeof navigator.share === 'function'

const link = computed(() => `${location.origin}/join/${props.nest.invite_code}`)
const qr = computed(() => {
  const svg = renderSVG(link.value, { border: 2, blackColor: '#0c111c', whiteColor: '#ffffff' })
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`
})

async function copy() {
  try {
    await copyText(link.value)
    copied.value = true
    setTimeout(() => (copied.value = false), 1600)
  } catch {
    toast('Kopyalanamadı, linki elle seç.', { tone: 'error' })
  }
}
function share() {
  navigator.share({ title: `${props.nest.name} · OweNest`, text: `${props.nest.name} grubuna katıl:`, url: link.value }).catch(() => {})
}
async function rotate() {
  const ok = await confirm({
    title: 'Davet linki yenilensin mi?',
    body: 'Eski link ve kod çalışmayı bırakır. Gruptakiler etkilenmez.',
    action: 'Yenile',
  })
  if (!ok) return
  try {
    const { invite_code } = await api(`/nests/${props.nest.id}/rotate_invite/`, { method: 'POST' })
    emit('rotated', invite_code)
    toast('Yeni davet linki hazır', { tone: 'success' })
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
</script>

<template>
  <div class="space-y-3">
    <div class="rounded-xl bg-surface-2 px-3.5 py-2.5">
      <p class="text-xs text-ink-3">Davet kodu</p>
      <p class="text-[17px] font-semibold tracking-wide tabular select-all">{{ nest.invite_code }}</p>
    </div>
    <div class="flex flex-wrap gap-2">
      <UiButton variant="secondary" size="sm" :icon="copied ? Check : Link" @click="copy">{{ copied ? 'Kopyalandı' : 'Linki kopyala' }}</UiButton>
      <UiButton v-if="canShare" variant="secondary" size="sm" :icon="Share2" @click="share">Paylaş</UiButton>
      <UiButton variant="secondary" size="sm" :icon="QrCode" :aria-expanded="showQr" @click="showQr = !showQr">QR kod</UiButton>
      <UiButton v-if="isOwner" variant="ghost" size="sm" :icon="RefreshCw" @click="rotate">Yenile</UiButton>
    </div>
    <img v-if="showQr" :src="qr" :alt="`${nest.name} davet linki QR kodu`" class="mx-auto size-48 rounded-xl border border-line bg-white p-2" />
  </div>
</template>
