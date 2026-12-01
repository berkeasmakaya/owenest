<script setup>
import { reactive, ref, watch, useId } from 'vue'
import { useRouter } from 'vue-router'
import { House, Tent } from '@lucide/vue'
import { useNests } from '../stores/nests'
import { errorText } from '../lib/api'
import { toast } from '../composables/useToast'
import UiButton from './ui/UiButton.vue'
import UiInput from './ui/UiInput.vue'
import UiOverlay from './ui/UiOverlay.vue'
import UiSegmented from './ui/UiSegmented.vue'
import UiSelect from './ui/UiSelect.vue'

const formId = useId()

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({ mode: { type: String, default: 'create' } })

const nests = useNests()
const router = useRouter()
const form = reactive({ name: '', kind: 'home', currency: 'TRY', code: '' })
const error = ref('')
const busy = ref(false)
const kinds = [
  { value: 'home', label: 'Ev', icon: House },
  { value: 'event', label: 'Etkinlik', icon: Tent },
]
const currencies = [
  { value: 'TRY', label: 'Türk lirası (₺)' },
  { value: 'EUR', label: 'Euro (€)' },
  { value: 'USD', label: 'ABD doları ($)' },
  { value: 'GBP', label: 'İngiliz sterlini (£)' },
]

watch(open, (value) => {
  if (!value) return
  Object.assign(form, { name: '', kind: 'home', currency: 'TRY', code: '' })
  error.value = ''
})

async function submit() {
  error.value = ''
  busy.value = true
  try {
    const nest =
      props.mode === 'create'
        ? await nests.create({ name: form.name.trim(), kind: form.kind, currency: form.currency })
        : await nests.join(form.code.trim().replace(/\/+$/, '').split('/').pop())
    open.value = false
    toast(props.mode === 'create' ? 'Grup oluşturuldu' : `${nest.name} grubuna katıldın`, { tone: 'success' })
    router.push(`/nests/${nest.id}`)
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay
    v-model:open="open"
    :title="mode === 'create' ? 'Yeni grup' : 'Gruba katıl'"
    :description="mode === 'create' ? 'Evin ya da bir etkinlik için.' : 'Arkadaşının paylaştığı davet kodunu gir.'"
  >
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="submit">
      <template v-if="mode === 'create'">
        <UiInput v-model="form.name" label="Grup adı" placeholder="Örn. Moda'daki ev, Kapadokya gezisi" maxlength="80" required />
        <div>
          <p class="mb-1.5 text-sm font-medium text-ink-2">Tür</p>
          <UiSegmented v-model="form.kind" label="Grup türü" :options="kinds" />
        </div>
        <UiSelect v-model="form.currency" label="Para birimi" :options="currencies" />
        <p class="text-sm text-ink-3">Para birimi ilk harcamadan sonra değiştirilemez.</p>
      </template>
      <UiInput v-else v-model="form.code" label="Davet kodu" autocapitalize="none" autocomplete="off" spellcheck="false" required />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <UiButton type="submit" :form="formId" block :loading="busy" :disabled="mode === 'create' ? !form.name.trim() : !form.code.trim()">
        {{ mode === 'create' ? 'Grubu oluştur' : 'Katıl' }}
      </UiButton>
    </template>
  </UiOverlay>
</template>
