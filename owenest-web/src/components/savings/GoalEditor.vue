<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { parseAmount } from '../../lib/format'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiIconButton from '../ui/UiIconButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'

const formId = useId()
const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({ goal: { type: Object, default: null } })
const emit = defineEmits(['saved'])

const today = () => new Date().toLocaleDateString('sv-SE')
const form = reactive({ title: '', target: '', deadline: '' })
const error = ref('')
const busy = ref(false)
const target = computed(() => parseAmount(form.target))

watch(open, (v) => {
  if (!v) return
  error.value = ''
  const g = props.goal
  Object.assign(form, g ? { title: g.title, target: g.target, deadline: g.deadline ?? '' } : { title: '', target: '', deadline: '' })
})

async function save() {
  if (!form.title.trim()) return (error.value = 'Hedefe bir isim ver.')
  if (!target.value) return (error.value = 'Geçerli bir tutar gir.')
  if (form.deadline && form.deadline < today()) return (error.value = 'Geçmiş bir tarih seçilemez.')
  busy.value = true
  error.value = ''
  const body = { title: form.title.trim(), target: target.value, deadline: form.deadline || null }
  try {
    if (props.goal) await api(`/savings/goals/${props.goal.id}/`, { method: 'PATCH', body })
    else await api('/savings/goals/', { method: 'POST', body })
    open.value = false
    toast('Hedef kaydedildi', { tone: 'success' })
    emit('saved')
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
async function remove() {
  if (!(await confirm({ title: 'Hedef silinsin mi?', body: 'Birikimin etkilenmez.', action: 'Sil', danger: true }))) return
  await api(`/savings/goals/${props.goal.id}/`, { method: 'DELETE' })
  open.value = false
  emit('saved')
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="goal ? 'Hedefi düzenle' : 'Birikim hedefi'" description="İlerleme toplam birikimine göre hesaplanır.">
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <UiInput v-model="form.title" label="Hedef" placeholder="Örn. Yaz tatili, araba peşinatı" maxlength="80" required />
      <UiInput v-model="form.target" label="Tutar" inputmode="decimal" placeholder="0" suffix="₺" class="text-lg font-semibold" required />
      <UiInput v-model="form.deadline" label="Ne zamana kadar?" type="date" :min="today()" hint="İsteğe bağlı; seçersen aylık ne ayırman gerektiğini gösteririz." />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <div class="flex gap-2">
        <UiIconButton v-if="goal" label="Sil" :icon="Trash2" class="text-neg hover:text-neg" @click="remove" />
        <UiButton type="submit" :form="formId" class="flex-1" size="lg" :loading="busy" :disabled="!target">Kaydet</UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
