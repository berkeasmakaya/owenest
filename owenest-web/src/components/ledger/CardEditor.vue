<script setup>
import { computed, reactive, ref, watch, useId } from 'vue'
import { Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import UiButton from '../ui/UiButton.vue'
import UiInput from '../ui/UiInput.vue'
import UiOverlay from '../ui/UiOverlay.vue'
import UiSelect from '../ui/UiSelect.vue'

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({ card: { type: Object, default: null } })
const emit = defineEmits(['deleted'])

const formId = useId()
const days = Array.from({ length: 31 }, (_, i) => ({ value: i + 1, label: `${i + 1}` }))
const currencies = ['TRY', 'EUR', 'USD', 'GBP'].map((c) => ({ value: c, label: c }))
const form = reactive({ name: '', statement_day: 8, due_day: 18, currency: 'TRY' })
const error = ref('')
const busy = ref(false)
const editing = computed(() => !!props.card)

watch(open, (v) => {
  if (!v) return
  error.value = ''
  const c = props.card
  Object.assign(form, c ? { name: c.name, statement_day: c.statement_day, due_day: c.due_day, currency: c.currency } : { name: '', statement_day: 8, due_day: 18, currency: 'TRY' })
})

async function save() {
  if (!form.name.trim()) return (error.value = 'Karta bir ad ver, örn. Bonus.')
  if (Number(form.statement_day) === Number(form.due_day)) return (error.value = 'Son ödeme günü kesim gününden farklı olmalı.')
  busy.value = true
  error.value = ''
  const body = { name: form.name.trim(), statement_day: Number(form.statement_day), due_day: Number(form.due_day), currency: form.currency }
  try {
    await api(editing.value ? `/ledger/cards/${props.card.id}/` : '/ledger/cards/', { method: editing.value ? 'PUT' : 'POST', body })
    open.value = false
    toast(editing.value ? 'Kart güncellendi' : 'Kart eklendi', { tone: 'success' })
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}

async function remove() {
  const ok = await confirm({
    title: `${props.card.name} silinsin mi?`,
    body: 'Bu kartla girdiğin harcamalar silinmez, nakit ödenmiş gibi harcama gününde cüzdandan düşer.',
    action: 'Kartı sil',
    danger: true,
  })
  if (!ok) return
  try {
    await api(`/ledger/cards/${props.card.id}/`, { method: 'DELETE' })
    open.value = false
    toast('Kart silindi')
    emit('deleted')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
</script>

<template>
  <UiOverlay
    v-model:open="open"
    :title="editing ? 'Kartı düzenle' : 'Kredi kartı ekle'"
    description="Kartla yaptığın harcamalar gider olarak hemen sayılır, cüzdanından ise ekstre ödendiğinde düşer."
  >
    <form :id="formId" class="space-y-5 pt-1" @submit.prevent="save">
      <UiInput v-model="form.name" label="Kart adı" placeholder="Örn. Bonus, Maximum" maxlength="40" />
      <div class="grid grid-cols-2 gap-3">
        <UiSelect v-model="form.statement_day" label="Hesap kesim günü" :options="days" />
        <UiSelect v-model="form.due_day" label="Son ödeme günü" :options="days" />
      </div>
      <p class="-mt-2 text-sm text-ink-3">Kesim gününe kadarki harcamalar o ayın ekstresine girer. Ekstre son ödeme gününde ödenmiş sayılır, erken ödersen tarihini değiştirebilirsin.</p>
      <UiSelect v-model="form.currency" label="Para birimi" :options="currencies" />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
    </form>
    <template #footer>
      <div class="flex gap-2">
        <UiButton v-if="editing" variant="ghost" :icon="Trash2" class="text-neg hover:text-neg" @click="remove">Sil</UiButton>
        <UiButton type="submit" :form="formId" class="flex-1" size="lg" :loading="busy">Kaydet</UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
