<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowLeftRight, Bell, BellRing, CheckCheck, Pencil, Plus, Repeat, Trash2, UserPlus } from '@lucide/vue'
import { api, errorText, nextPath } from '../lib/api'
import { notificationText } from '../lib/notificationText'
import { useAuth } from '../stores/auth'
import { useNotifications } from '../stores/notifications'
import { useBreakpoint } from '../composables/useBreakpoint'
import PageHeader from '../components/PageHeader.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const auth = useAuth()
const store = useNotifications()
const { isDesktop } = useBreakpoint()
const router = useRouter()
const items = ref([])
const next = ref(null)
const loaded = ref(false)
const error = ref('')

const icons = {
  'expense.created': Plus,
  'expense.updated': Pencil,
  'expense.deleted': Trash2,
  'settlement.created': ArrowLeftRight,
  'reminder.weekly': BellRing,
  'reminder.nudge': BellRing,
  'member.joined': UserPlus,
  'recurring.created': Repeat,
  'recurring.failed': Repeat,
}
const rtf = new Intl.RelativeTimeFormat('tr', { numeric: 'auto' })
function ago(iso) {
  const sec = (new Date(iso) - Date.now()) / 1000
  for (const [limit, unit, div] of [[60, 'second', 1], [3600, 'minute', 60], [86400, 'hour', 3600], [604800, 'day', 86400]]) {
    if (Math.abs(sec) < limit) return rtf.format(Math.round(sec / div), unit)
  }
  return new Intl.DateTimeFormat('tr-TR', { day: 'numeric', month: 'short' }).format(new Date(iso))
}

async function load(path = '/notifications/') {
  try {
    const page = await api(path)
    items.value.push(...page.results)
    next.value = nextPath(page.next)
  } catch (err) {
    error.value = errorText(err)
  } finally {
    loaded.value = true
  }
}
async function open(n) {
  if (!n.read) {
    n.read = true
    store.markRead([n.id]).catch(() => {})
  }
  if (n.nest) router.push(`/nests/${n.nest.id}`)
}
async function readAll() {
  await store.markRead()
  items.value.forEach((n) => (n.read = true))
}
onMounted(() => load())
</script>

<template>
  <PageHeader title="Bildirimler" back="/" :subtitle="isDesktop ? 'Gruplarındaki son gelişmeler' : ''">
    <template #actions>
      <UiButton v-if="store.unread" variant="ghost" :icon="CheckCheck" @click="readAll">Tümünü okundu say</UiButton>
    </template>
  </PageHeader>

  <div class="px-4 pb-10 lg:max-w-3xl lg:px-10">
    <div v-if="!loaded" class="space-y-2"><UiSkeleton v-for="i in 5" :key="i" class="h-16" /></div>
    <p v-else-if="error" role="alert" class="rounded-xl bg-neg-soft px-4 py-3 text-sm text-neg">{{ error }}</p>
    <div v-else-if="!items.length" class="rounded-2xl border border-dashed border-line bg-surface">
      <UiEmpty :icon="Bell" title="Henüz bildirim yok" text="Biri harcama eklediğinde, ödeme yaptığında ya da borcunu hatırlattığında burada görürsün." />
    </div>
    <ul v-else class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
      <li v-for="n in items" :key="n.id">
        <button type="button" class="flex w-full cursor-pointer items-start gap-3 px-4 py-3.5 text-left hover:bg-surface-2" @click="open(n)">
          <span class="relative mt-0.5 grid size-10 shrink-0 place-items-center rounded-full bg-surface-2 text-ink-2">
            <component :is="icons[n.verb] ?? Bell" class="size-[18px]" aria-hidden="true" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block text-[15px]" :class="n.read ? 'text-ink-2' : 'font-medium text-ink'">{{ notificationText(n, auth.user.id) }}</span>
            <span class="block text-sm text-ink-3"><time :datetime="n.created_at">{{ ago(n.created_at) }}</time></span>
          </span>
          <span v-if="!n.read" class="mt-2 size-2.5 shrink-0 rounded-full bg-brand" aria-label="Okunmadı"></span>
        </button>
      </li>
    </ul>
    <UiButton v-if="next" variant="secondary" block class="mt-4" @click="load(next)">Daha eski bildirimler</UiButton>
  </div>
</template>
