<script setup>
import { onMounted, ref } from 'vue'
import { Pause, Play, Repeat, Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { dayWithSuffix, formatDate, formatMoney } from '../../lib/format'
import { ledgerCategory } from '../../lib/ledgerCategories'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'

const emit = defineEmits(['changed'])
const items = ref([])

const name = (p) => p.title || ledgerCategory[p.category]?.label
const day = (p) => Number(p.start_date.slice(8, 10))
const finished = (p) => p.count && p.done >= p.count

async function load() {
  const today = new Date().toLocaleDateString('sv-SE')
  // Finished plans stay visible for a month after the last installment.
  items.value = (await api('/ledger/plans/').catch(() => [])).filter((p) => !finished(p) || p.next_run > today)
}
async function toggle(p) {
  try {
    Object.assign(p, await api(`/ledger/plans/${p.id}/`, { method: 'PATCH', body: { active: !p.active } }))
    toast(p.active ? 'Devam ediyor' : 'Duraklatıldı')
    emit('changed')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}
async function remove(p) {
  const ok = await confirm({ title: `“${name(p)}” silinsin mi?`, body: 'Şimdiye kadar eklenen kayıtlar kalır, yenileri eklenmez.', action: 'Sil', danger: true })
  if (!ok) return
  await api(`/ledger/plans/${p.id}/`, { method: 'DELETE' })
  items.value = items.value.filter((x) => x.id !== p.id)
}
onMounted(load)
defineExpose({ load })
</script>

<template>
  <section v-if="items.length" aria-label="Düzenli ve taksitli" class="rounded-2xl border border-line bg-surface p-4 shadow-1">
    <h2 class="mb-1 flex items-center gap-2 text-sm font-medium text-ink-2"><Repeat class="size-4" aria-hidden="true" />Düzenli ve taksitli</h2>
    <ul class="divide-y divide-line">
      <li v-for="p in items" :key="p.id" class="flex items-center gap-3 py-2.5">
        <component :is="ledgerCategory[p.category]?.icon" class="size-[18px] shrink-0 text-ink-3" aria-hidden="true" />
        <div class="min-w-0 flex-1">
          <p class="truncate font-medium" :class="!p.active && 'text-ink-3'">
            {{ name(p) }} ·
            <span class="tabular" :class="p.kind === 'income' && p.active && 'text-pos'">{{ formatMoney(p.monthly, p.currency) }}</span><span class="text-ink-3">/ay</span>
          </p>
          <p class="truncate text-sm text-ink-3">
            <template v-if="p.count">{{ p.done }}/{{ p.count }} taksit · </template>
            <template v-if="finished(p)">Tamamlandı</template>
            <template v-else-if="!p.active">Duraklatıldı</template>
            <template v-else-if="p.count">sıradaki {{ formatDate(p.next_run, { day: 'numeric', month: 'long' }) }}</template>
            <template v-else>Her ayın {{ dayWithSuffix(day(p)) }}</template>
          </p>
        </div>
        <button
          v-if="!finished(p)"
          type="button"
          class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-ink"
          :aria-label="p.active ? `${name(p)} duraklat` : `${name(p)} devam ettir`"
          @click="toggle(p)"
        >
          <component :is="p.active ? Pause : Play" class="size-4" aria-hidden="true" />
        </button>
        <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-neg" :aria-label="`${name(p)} sil`" @click="remove(p)">
          <Trash2 class="size-4" aria-hidden="true" />
        </button>
      </li>
    </ul>
  </section>
</template>
