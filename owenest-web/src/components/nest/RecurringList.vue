<script setup>
import { onMounted, ref } from 'vue'
import { Pause, Play, Repeat, Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { dayWithSuffix, formatDate, formatMoney } from '../../lib/format'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'

const props = defineProps({
  nest: { type: Object, required: true },
  meId: { type: Number, required: true },
})
const items = ref([])
const base = () => `/nests/${props.nest.id}/recurring/`

const total = (r) => r.template.amount ?? (r.template.split.items ?? []).reduce((s, i) => s + Number(i.amount), 0)
const canEdit = (r) => r.created_by.id === props.meId || props.nest.owner_id === props.meId

async function load() {
  items.value = await api(base()).catch(() => [])
}
async function toggle(r) {
  try {
    const updated = await api(`${base()}${r.id}/`, { method: 'PATCH', body: { active: !r.active } })
    Object.assign(r, updated)
    toast(updated.active ? 'Tekrar başladı' : 'Duraklatıldı')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
async function remove(r) {
  if (!(await confirm({ title: `“${r.title}” tekrarı silinsin mi?`, body: 'Daha önce eklenen harcamalar silinmez.', action: 'Sil', danger: true }))) return
  await api(`${base()}${r.id}/`, { method: 'DELETE' })
  items.value = items.value.filter((x) => x.id !== r.id)
}
onMounted(load)
defineExpose({ load })
</script>

<template>
  <section v-if="items.length" aria-label="Düzenli harcamalar" class="mb-5 rounded-2xl border border-line bg-surface p-4 shadow-1">
    <h2 class="mb-2 flex items-center gap-2 text-sm font-medium text-ink-2"><Repeat class="size-4" aria-hidden="true" />Her ay otomatik eklenenler</h2>
    <ul class="divide-y divide-line">
      <li v-for="r in items" :key="r.id" class="flex items-center gap-3 py-2.5">
        <div class="min-w-0 flex-1">
          <p class="truncate font-medium" :class="!r.active && 'text-ink-3'">{{ r.title }} · {{ formatMoney(total(r), nest.currency) }}</p>
          <p class="text-sm" :class="r.active ? 'text-ink-3' : 'text-neg'">
            <template v-if="r.active">
              Her ayın {{ dayWithSuffix(r.day_of_month) }}<template v-if="r.day_of_month > 28"> (kısa aylarda son gün)</template>
              · sıradaki {{ formatDate(r.next_run, { day: 'numeric', month: 'long' }) }}
            </template>
            <template v-else>Durduruldu<template v-if="r.last_error">: {{ r.last_error }}</template></template>
          </p>
        </div>
        <template v-if="canEdit(r)">
          <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-ink" :aria-label="r.active ? `${r.title} tekrarını duraklat` : `${r.title} tekrarını başlat`" @click="toggle(r)">
            <component :is="r.active ? Pause : Play" class="size-4" aria-hidden="true" />
          </button>
          <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-neg" :aria-label="`${r.title} tekrarını sil`" @click="remove(r)">
            <Trash2 class="size-4" aria-hidden="true" />
          </button>
        </template>
      </li>
    </ul>
  </section>
</template>
