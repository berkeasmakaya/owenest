<script setup>
import { onMounted } from 'vue'
import { Bell, House, Moon, PiggyBank, Plus, Sun, SunMoon, Tent, Wallet } from '@lucide/vue'
import { useNotifications } from '../../stores/notifications'
import UiBadge from '../ui/UiBadge.vue'
import { useAuth } from '../../stores/auth'
import { useNests } from '../../stores/nests'
import { theme } from '../../composables/useTheme'
import BrandMark from '../BrandMark.vue'
import UiAvatar from '../ui/UiAvatar.vue'
import UiMoney from '../ui/UiMoney.vue'
import UiSkeleton from '../ui/UiSkeleton.vue'

const auth = useAuth()
const nests = useNests()
const loadNests = () => nests.load().catch(() => {})
const notifications = useNotifications()
onMounted(() => {
  loadNests()
  notifications.start()
})

const nav = [
  { to: '/', label: 'Genel bakış', icon: House },
  { to: '/ledger', label: 'Cüzdan', icon: Wallet },
  { to: '/birikim', label: 'Birikim', icon: PiggyBank },
  { to: '/notifications', label: 'Bildirimler', icon: Bell, badge: true },
]
const themes = { system: SunMoon, light: Sun, dark: Moon }
const themeLabels = { system: 'Tema: sistem', light: 'Tema: açık', dark: 'Tema: koyu' }
const order = ['system', 'light', 'dark']
function cycleTheme() {
  theme.value = order[(order.indexOf(theme.value) + 1) % order.length]
}
const linkBase = 'flex h-10 items-center gap-3 rounded-lg px-3 text-[15px] transition-colors'
</script>

<template>
  <div class="grid min-h-dvh grid-cols-[17rem_minmax(0,1fr)]">
    <aside class="sticky top-0 flex h-dvh flex-col border-r border-line bg-surface">
      <RouterLink to="/" class="flex items-center gap-2.5 px-5 pt-6 pb-5">
        <BrandMark :size="30" />
        <span class="text-[17px] font-semibold tracking-tight text-ink">OweNest</span>
      </RouterLink>

      <nav aria-label="Ana menü" class="px-3">
        <RouterLink
          v-for="item in nav"
          :key="item.to"
          :to="item.to"
          :class="[linkBase, $route.path === item.to ? 'bg-surface-2 font-medium text-ink' : 'text-ink-2 hover:bg-surface-2 hover:text-ink']"
        >
          <component :is="item.icon" class="size-[18px]" aria-hidden="true" />{{ item.label }}
          <UiBadge v-if="item.badge" :count="notifications.unread" class="ml-auto" />
        </RouterLink>
      </nav>

      <div class="mt-6 flex items-center justify-between px-6 pb-2">
        <h2 class="text-[13px] font-medium text-ink-3">Gruplar</h2>
        <RouterLink
          :to="{ path: '/', query: { yeni: 'grup' } }"
          class="grid size-7 place-items-center rounded-md text-ink-3 hover:bg-surface-2 hover:text-ink"
          aria-label="Yeni grup"
          title="Yeni grup"
        >
          <Plus class="size-4" aria-hidden="true" />
        </RouterLink>
      </div>
      <nav aria-label="Gruplar" class="min-h-0 flex-1 overflow-y-auto px-3 pb-4">
        <RouterLink
          v-for="nest in nests.active"
          :key="nest.id"
          :to="`/nests/${nest.id}`"
          :class="[
            linkBase,
            'h-11',
            $route.path === `/nests/${nest.id}` ? 'bg-surface-2 text-ink' : 'text-ink-2 hover:bg-surface-2 hover:text-ink',
          ]"
        >
          <component :is="nest.kind === 'home' ? House : Tent" class="size-[18px] shrink-0 text-ink-3" aria-hidden="true" />
          <span class="min-w-0 flex-1 truncate">{{ nest.name }}</span>
          <span v-if="Number(nest.my_net)" class="text-right leading-tight">
            <UiMoney :value="nest.my_net" :currency="nest.currency" tone abs class="block text-[13px]" />
            <span class="block text-[11px] text-ink-3">{{ Number(nest.my_net) > 0 ? 'alacak' : 'borç' }}</span>
          </span>
        </RouterLink>
        <div v-if="nests.failed" class="px-3 py-2 text-sm text-ink-2">
          Gruplar yüklenemedi.
          <button type="button" class="cursor-pointer font-medium text-brand underline" @click="loadNests">Tekrar dene</button>
        </div>
        <div v-else-if="!nests.loaded" class="space-y-2 px-3 pt-1" aria-hidden="true">
          <UiSkeleton v-for="i in 3" :key="i" class="h-8 bg-line!" />
        </div>
        <p v-if="nests.loaded && !nests.active.length" class="px-3 py-2 text-sm text-ink-3">Henüz grup yok.</p>
      </nav>

      <div class="flex items-center gap-2 border-t border-line p-3">
        <RouterLink
          to="/profile"
          class="flex min-w-0 flex-1 items-center gap-2.5 rounded-lg p-2 hover:bg-surface-2"
          :class="$route.path === '/profile' && 'bg-surface-2'"
        >
          <UiAvatar :name="auth.user.label" :seed="auth.user.id" size="sm" />
          <span class="min-w-0">
            <span class="block truncate text-sm font-medium text-ink">{{ auth.user.label }}</span>
            <span class="block truncate text-xs text-ink-3">Profil ve ayarlar</span>
          </span>
        </RouterLink>
        <button
          type="button"
          class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-ink"
          :aria-label="themeLabels[theme]"
          :title="themeLabels[theme]"
          @click="cycleTheme"
        >
          <component :is="themes[theme]" class="size-[18px]" aria-hidden="true" />
        </button>
      </div>
    </aside>
    <main class="min-w-0"><slot /></main>
  </div>
</template>
