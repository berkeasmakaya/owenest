<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Ticket } from '@lucide/vue'
import { useNests } from '../stores/nests'
import { errorText } from '../lib/api'
import { toast } from '../composables/useToast'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'

const props = defineProps({ code: { type: String, required: true } })
const nests = useNests()
const router = useRouter()
const error = ref('')

onMounted(async () => {
  try {
    const nest = await nests.join(props.code)
    toast(`${nest.name} grubuna katıldın`, { tone: 'success' })
    router.replace(`/nests/${nest.id}`)
  } catch (err) {
    error.value = err.status === 404 ? 'Bu davet linki geçersiz ya da yenilenmiş. Grup sahibinden yeni link iste.' : errorText(err)
  }
})
</script>

<template>
  <div class="grid min-h-[70dvh] place-items-center px-4">
    <UiEmpty v-if="error" :icon="Ticket" title="Gruba katılamadın" :text="error">
      <UiButton to="/gruplar">Gruplarıma dön</UiButton>
    </UiEmpty>
    <p v-else class="text-ink-2" role="status">Gruba katılıyorsun…</p>
  </div>
</template>
