<script setup>
import { onMounted, ref } from 'vue'
import { ArrowLeftRight, Crown, History, Pencil, Plus, Trash2, UserMinus } from '@lucide/vue'
import { api, errorText, nextPath } from '../../lib/api'
import { formatMoney } from '../../lib/format'
import { categoryMap } from '../../lib/categories'
import UiButton from '../ui/UiButton.vue'
import UiEmpty from '../ui/UiEmpty.vue'
import UiSkeleton from '../ui/UiSkeleton.vue'

const props = defineProps({
  nest: { type: Object, required: true },
  meId: { type: Number, required: true },
})
const items = ref([])
const next = ref(null)
const loaded = ref(false)
const error = ref('')

const icons = {
  'expense.created': Plus,
  'expense.updated': Pencil,
  'expense.deleted': Trash2,
  'settlement.created': ArrowLeftRight,
  'settlement.deleted': ArrowLeftRight,
  'member.left': UserMinus,
  'member.removed': UserMinus,
  'owner.changed': Crown,
}
const nameOf = (id) => (id === props.meId ? 'sen' : (props.nest.members.find((m) => m.id === id)?.label ?? 'eski bir üye'))
const actor = (a) => (a.actor ? (a.actor.id === props.meId ? 'Sen' : a.actor.label) : 'Silinmiş bir hesap')
const money = (v) => formatMoney(v, props.nest.currency)

const verbs = { 'expense.created': 'ekledi', 'expense.updated': 'düzenledi', 'expense.deleted': 'sildi' }
const people = (map) => Object.keys(map ?? {}).map((id) => nameOf(Number(id)))

// Headline plus detail lines for one entry, from the reader's side.
function describe(a) {
  const d = a.data
  if (verbs[a.verb]) {
    const e = a.verb === 'expense.updated' ? d.after : d
    const lines = []
    const payers = people(e.payers)
    if (payers.length) lines.push(`${cap(payers.join(', '))} ödedi`)
    const share = e.shares?.[String(props.meId)]
    if (share && a.verb !== 'expense.deleted') lines.push(`senin payın ${money(share)}`)
    if (a.verb === 'expense.updated' && d.before.amount !== d.after.amount) lines.unshift(`${money(d.before.amount)} → ${money(d.after.amount)}`)
    else lines.unshift(money(e.amount))
    const mine = a.actor?.id === props.meId
    return { title: `${actor(a)} “${e.title}” ${verbs[a.verb]}${mine ? 'n' : ''}`, detail: lines.join(' · '), note: e.note, icon: categoryMap[e.category]?.icon }
  }
  switch (a.verb) {
    case 'settlement.created':
      return { title: `Ödeme: ${cap(nameOf(d.from_user))} → ${nameOf(d.to_user)}`, detail: money(d.amount), note: d.note, by: true }
    case 'settlement.deleted':
      return { title: d.from_user ? `Ödeme geri alındı: ${cap(nameOf(d.from_user))} → ${nameOf(d.to_user)}` : 'Bir ödeme geri alındı', detail: money(d.amount), by: true }
    case 'member.left':
      return { title: `${actor(a)} gruptan ayrıldı` }
    case 'member.removed':
      return { title: `${cap(nameOf(a.target_id))} gruptan çıkarıldı` }
    case 'owner.changed':
      return { title: `Grup sahibi artık ${nameOf(a.target_id)}` }
    default:
      return { title: 'Bir değişiklik yapıldı' }
  }
}
const cap = (text) => text.charAt(0).toLocaleUpperCase('tr-TR') + text.slice(1)

const rtf = new Intl.RelativeTimeFormat('tr', { numeric: 'auto' })
function ago(iso) {
  const sec = (new Date(iso) - Date.now()) / 1000
  const steps = [
    [60, 'second'],
    [3600, 'minute', 60],
    [86400, 'hour', 3600],
    [604800, 'day', 86400],
  ]
  for (const [limit, unit, div = 1] of steps) if (Math.abs(sec) < limit) return rtf.format(Math.round(sec / div), unit)
  return new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'short' }).format(new Date(iso))
}

async function load(path = `/nests/${props.nest.id}/activity/`) {
  try {
    const page = await api(path)
    items.value.push(...page.results)
    next.value = nextPath(page.next)
    error.value = ''
  } catch (err) {
    error.value = errorText(err)
  } finally {
    loaded.value = true
  }
}
onMounted(() => load())
defineExpose({
  refresh: () => {
    items.value = []
    return load()
  },
})
</script>

<template>
  <div>
    <div v-if="!loaded" class="space-y-2"><UiSkeleton v-for="i in 4" :key="i" class="h-14" /></div>
    <p v-else-if="error && !items.length" class="text-sm text-neg">{{ error }}</p>
    <UiEmpty v-else-if="!items.length" :icon="History" title="Henüz hareket yok" text="Eklenen, düzenlenen ve silinen her harcama burada görünür." />
    <ol v-else class="space-y-1">
      <li v-for="a in items" :key="a.id" class="flex gap-3 rounded-xl px-1 py-3">
        <span class="relative grid size-10 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
          <component :is="describe(a).icon ?? icons[a.verb] ?? History" class="size-[18px]" aria-hidden="true" />
          <span v-if="describe(a).icon" class="absolute -right-1 -bottom-1 grid size-5 place-items-center rounded-full bg-surface text-ink-3 ring-1 ring-line">
            <component :is="icons[a.verb]" class="size-3" aria-hidden="true" />
          </span>
        </span>
        <div class="min-w-0 flex-1">
          <p class="text-[15px] font-medium text-ink">{{ describe(a).title }}</p>
          <p v-if="describe(a).detail" class="text-sm text-ink-2 tabular">{{ describe(a).detail }}</p>
          <p v-if="describe(a).note" class="mt-1 rounded-lg bg-surface-2 px-2.5 py-1.5 text-sm break-words text-ink-2">{{ describe(a).note }}</p>
          <p class="mt-0.5 text-[13px] text-ink-3"><time :datetime="a.created_at">{{ ago(a.created_at) }}</time><template v-if="describe(a).by || !verbs[a.verb]"> · {{ actor(a) }}</template></p>
        </div>
      </li>
    </ol>
    <UiButton v-if="next" variant="secondary" block class="mt-3" @click="load(next)">Daha eski hareketler</UiButton>
  </div>
</template>
