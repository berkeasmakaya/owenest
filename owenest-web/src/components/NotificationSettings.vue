<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api, errorText } from '../lib/api'
import { disablePush, enablePush, preloadPush, pushState, pushStateNow } from '../lib/push'
import { toast } from '../composables/useToast'
import UiSwitch from './ui/UiSwitch.vue'

const prefs = reactive({ expenses: true, payments: true, reminders: true, group: true })
const loaded = ref(false)
const rows = [
  { key: 'expenses', label: 'Harcamalar', description: 'Seni ilgilendiren bir harcama eklenince, düzenlenince ya da silinince.' },
  { key: 'payments', label: 'Ödemeler', description: 'Biri sana ödeme yaptığında ya da senden ödeme aldığında.' },
  { key: 'reminders', label: 'Hatırlatmalar', description: 'Haftalık borç özeti ve arkadaşlarının hatırlatmaları.' },
  { key: 'group', label: 'Grup', description: 'Gruplarına yeni biri katıldığında.' },
]

const push = ref(pushStateNow() ?? 'checking')
const pushBusy = ref(false)
const pushNotes = {
  insecure: 'Anlık bildirimler güvenli (HTTPS) bağlantı gerektirir.',
  'ios-install': 'iPhone’da önce yukarıdaki adımlarla uygulamayı ana ekrana ekle, sonra simgeden aç.',
  unsupported: 'Bu tarayıcı anlık bildirimleri desteklemiyor.',
  'off-server': 'Anlık bildirimler henüz bu sunucuda etkin değil.',
  denied: 'Bildirim izni reddedilmiş. Tarayıcı ya da telefon ayarlarından izin verip sayfayı yenile.',
}
const pushOn = computed(() => push.value === 'on')
const pushNote = computed(() => pushNotes[push.value] ?? 'Uygulama kapalıyken de bu cihaza bildirim gelir.')

async function togglePush(value) {
  pushBusy.value = true
  try {
    if (value) {
      const ok = await enablePush()
      if (!ok) toast('Bildirim izni verilmedi.', { tone: 'error' })
    } else {
      await disablePush()
    }
  } catch (err) {
    console.error(err)
    toast(err?.status ? errorText(err) : 'Bildirimler açılamadı, biraz sonra tekrar dene.', { tone: 'error' })
  } finally {
    push.value = await pushState().catch(() => 'unsupported')
    pushBusy.value = false
  }
}

onMounted(async () => {
  preloadPush()
  pushState()
    .then((state) => (push.value = state))
    .catch(() => (push.value = 'unsupported'))
  try {
    Object.assign(prefs, await api('/notifications/settings/'))
  } finally {
    loaded.value = true
  }
})

async function update(key, value) {
  prefs[key] = value
  try {
    await api('/notifications/settings/', { method: 'PATCH', body: { [key]: value } })
  } catch (err) {
    prefs[key] = !value
    toast(errorText(err), { tone: 'error' })
  }
}
</script>

<template>
  <div class="divide-y divide-line">
    <UiSwitch
      :model-value="pushOn"
      label="Bu cihazda anlık bildirim"
      :description="pushNote"
      :disabled="pushBusy || !['ready', 'on'].includes(push)"
      @update:model-value="togglePush"
    />
    <UiSwitch
      v-for="r in rows"
      :key="r.key"
      :model-value="prefs[r.key]"
      :label="r.label"
      :description="r.description"
      :disabled="!loaded"
      @update:model-value="(v) => update(r.key, v)"
    />
  </div>
</template>
