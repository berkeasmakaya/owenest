<script setup>
import { onMounted, reactive, ref } from 'vue'
import { api, errorText } from '../lib/api'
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

onMounted(async () => {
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
