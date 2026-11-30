<script setup>
import { computed, ref } from 'vue'
import { Pencil, Trash2 } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { categoryMap } from '../../lib/categories'
import { formatDate, formatMoney } from '../../lib/format'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import UiAvatar from '../ui/UiAvatar.vue'
import UiButton from '../ui/UiButton.vue'
import UiOverlay from '../ui/UiOverlay.vue'

const open = defineModel('open', { type: Boolean, default: false })
const props = defineProps({
  expense: { type: Object, default: null },
  nest: { type: Object, required: true },
  meId: { type: Number, required: true },
})
const emit = defineEmits(['edit', 'deleted'])
const busy = ref(false)

const methodLabels = { equal: 'Eşit bölündü', exact: 'Tutara göre', percent: 'Yüzdeye göre', shares: 'Paya göre', itemized: 'Kalem kalem' }
const name = (user) => (user.id === props.meId ? 'Sen' : user.label)
const people = computed(() => {
  const map = new Map(props.nest.members.map((m) => [m.id, m]))
  for (const row of [...(props.expense?.payers ?? []), ...(props.expense?.shares ?? [])]) map.set(row.user.id, row.user)
  return map
})
const myShare = computed(() => props.expense?.shares.find((s) => s.user.id === props.meId)?.amount)
const money = (v) => formatMoney(v, props.nest.currency)

async function remove() {
  const ok = await confirm({
    title: 'Harcama silinsin mi?',
    body: `"${props.expense.title}" silinecek ve bakiyeler yeniden hesaplanacak. Bu işlem değişiklik geçmişinde görünür.`,
    action: 'Sil',
    danger: true,
  })
  if (!ok) return
  busy.value = true
  try {
    await api(`/nests/${props.nest.id}/expenses/${props.expense.id}/`, { method: 'DELETE' })
    open.value = false
    toast('Harcama silindi')
    emit('deleted')
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <UiOverlay v-model:open="open" :title="expense?.title ?? 'Harcama'" :description="expense ? `${categoryMap[expense.category]?.label} · ${formatDate(expense.date, { day: 'numeric', month: 'long', year: 'numeric' })}` : ''" width="32rem">
    <div v-if="expense" class="space-y-6 pt-1">
      <div class="flex items-end justify-between gap-4">
        <div>
          <p class="text-[32px] leading-tight font-semibold tracking-tight tabular">{{ money(expense.amount) }}</p>
          <p class="text-sm text-ink-2">{{ methodLabels[expense.split_method] }}</p>
        </div>
        <div v-if="myShare" class="text-right">
          <p class="text-sm text-ink-2">Senin payın</p>
          <p class="text-lg font-semibold tabular">{{ money(myShare) }}</p>
        </div>
      </div>

      <section>
        <h3 class="mb-2 text-sm font-medium text-ink-2">Ödeyen</h3>
        <ul class="divide-y divide-line rounded-xl border border-line">
          <li v-for="p in expense.payers" :key="p.user.id" class="flex items-center gap-3 px-3 py-2.5">
            <UiAvatar :name="p.user.label" :seed="p.user.id" size="sm" />
            <span class="flex-1">{{ name(p.user) }}</span>
            <span class="font-medium tabular">{{ money(p.amount) }}</span>
          </li>
        </ul>
      </section>

      <section v-if="expense.split_method === 'itemized'">
        <h3 class="mb-2 text-sm font-medium text-ink-2">Kalemler</h3>
        <ul class="divide-y divide-line rounded-xl border border-line">
          <li v-for="item in expense.items" :key="item.id" class="px-3 py-2.5">
            <div class="flex justify-between gap-3">
              <span class="font-medium">{{ item.name }}</span>
              <span class="tabular">{{ money(item.amount) }}</span>
            </div>
            <p class="text-sm text-ink-3">{{ item.participants.map((id) => (id === meId ? 'Sen' : (people.get(id)?.label ?? '?'))).join(', ') }}</p>
          </li>
        </ul>
      </section>

      <section>
        <h3 class="mb-2 text-sm font-medium text-ink-2">Kimin payı ne kadar?</h3>
        <ul class="divide-y divide-line rounded-xl border border-line">
          <li v-for="s in expense.shares" :key="s.user.id" class="flex items-center gap-3 px-3 py-2.5" :class="s.user.id === meId && 'bg-brand-soft/50'">
            <UiAvatar :name="s.user.label" :seed="s.user.id" size="sm" />
            <span class="flex-1">{{ name(s.user) }}</span>
            <span v-if="expense.split_method === 'percent'" class="text-sm text-ink-3 tabular">%{{ Number(s.value).toLocaleString('tr-TR') }}</span>
            <span v-else-if="expense.split_method === 'shares'" class="text-sm text-ink-3 tabular">{{ Number(s.value).toLocaleString('tr-TR') }} pay</span>
            <span class="w-28 text-right font-medium tabular">{{ money(s.amount) }}</span>
          </li>
        </ul>
      </section>

      <p v-if="expense.note" class="rounded-xl bg-surface-2 px-3.5 py-3 text-[15px] text-ink-2">{{ expense.note }}</p>

      <p class="text-sm text-ink-3">
        {{ name(expense.created_by) }} ekledi · {{ formatDate(expense.created_at, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) }}
        <template v-if="expense.version > 1"> · düzenlendi</template>
      </p>
    </div>

    <template v-if="expense?.can_edit" #footer>
      <div class="flex gap-2">
        <UiButton variant="ghost" :icon="Trash2" class="text-neg hover:text-neg" :loading="busy" @click="remove">Sil</UiButton>
        <UiButton variant="secondary" :icon="Pencil" class="flex-1" @click="emit('edit', expense)">Düzenle</UiButton>
      </div>
    </template>
  </UiOverlay>
</template>
