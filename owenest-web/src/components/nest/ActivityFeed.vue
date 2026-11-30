<script setup>
import { onMounted, ref } from 'vue'
import { ArrowLeftRight, Crown, History, Pencil, Plus, Trash2, UserMinus } from '@lucide/vue'
import { api, errorText, nextPath } from '../../lib/api'
import { formatMoney } from '../../lib/format'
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

function sentence(a) {
  const d = a.data
  switch (a.verb) {
    case 'expense.created':
      return `“${d.title}” eklendi · ${money(d.amount)}`
    case 'expense.updated':
      return d.before.amount !== d.after.amount
        ? `“${d.after.title}” düzenlendi · ${money(d.before.amount)} → ${money(d.after.amount)}`
        : `“${d.after.title}” düzenlendi`
    case 'expense.deleted':
      return `“${d.title}” silindi · ${money(d.amount)}`
    case 'settlement.created':
      return `Ödeme: ${cap(nameOf(d.from_user))} → ${nameOf(d.to_user)} · ${money(d.amount)}`
    case 'settlement.deleted':
      return `Bir ödeme kaydı geri alındı · ${money(d.amount)}`
    case 'member.left':
      return 'Gruptan ayrıldı'
    case 'member.removed':
      return `${cap(nameOf(a.target_id))} gruptan çıkarıldı`
    case 'owner.changed':
      return `Grup sahibi artık ${nameOf(a.target_id)}`
    default:
      return 'Bir değişiklik yapıldı'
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
      <li v-for="a in items" :key="a.id" class="flex gap-3 rounded-xl px-1 py-2.5">
        <span class="grid size-9 shrink-0 place-items-center rounded-full bg-surface-2 text-ink-2">
          <component :is="icons[a.verb] ?? History" class="size-4" aria-hidden="true" />
        </span>
        <div class="min-w-0">
          <p class="text-[15px] text-ink">{{ sentence(a) }}</p>
          <p class="text-sm text-ink-3">{{ actor(a) }} · <time :datetime="a.created_at">{{ ago(a.created_at) }}</time></p>
        </div>
      </li>
    </ol>
    <UiButton v-if="next" variant="secondary" block class="mt-3" @click="load(next)">Daha eski hareketler</UiButton>
  </div>
</template>
