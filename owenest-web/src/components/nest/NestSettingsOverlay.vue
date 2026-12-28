<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import { useNests } from '../../stores/nests'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({ nest: { type: Object, required: true } })
const emit = defineEmits(['saved'])
const router = useRouter()
const nests = useNests()
const name = ref('')
const error = ref('')
const busy = ref(false)

watch(open, (v) => {
  if (v) {
    name.value = props.nest.name
    error.value = ''
  }
})

async function rename() {
  busy.value = true
  try {
    await api(`/nests/${props.nest.id}/`, { method: 'PATCH', body: { name: name.value.trim() } })
    await nests.load({ force: true })
    toast('Grup adı güncellendi', { tone: 'success' })
    open.value = false
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}

async function remove() {
  const ok = await confirm({
    title: `“${props.nest.name}” silinsin mi?`,
    body: 'Tüm harcamalar ve geçmiş kalıcı olarak silinir. Açık borç varken grup silinemez.',
    action: 'Grubu sil',
    danger: true,
  })
  if (!ok) return
  try {
    await api(`/nests/${props.nest.id}/`, { method: 'DELETE' })
    await nests.load({ force: true })
    toast('Grup silindi')
    router.replace('/gruplar')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" title="Grup ayarları">
    <div class="space-y-8 pt-1">
      <form class="space-y-3" @submit.prevent="rename">
        <UiInput v-model="name" label="Grup adı" maxlength="80" :error="error" />
        <UiButton type="submit" :loading="busy" :disabled="!name.trim() || name.trim() === nest.name">Kaydet</UiButton>
      </form>
      <div class="rounded-xl border border-neg/30 p-4">
        <h3 class="font-semibold">Grubu sil</h3>
        <p class="mt-1 text-sm text-ink-2">Herkes ödeştiyse grubu tüm geçmişiyle silebilirsin.</p>
        <UiButton variant="danger" size="sm" :icon="Trash2" class="mt-3" @click="remove">Grubu sil</UiButton>
      </div>
    </div>
  </UiOverlay>
</template>
