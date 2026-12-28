<script setup>
import { onMounted } from 'vue'
import { PiggyBank, User, UsersRound, Wallet } from '@lucide/vue'
import { useNotifications } from '../../stores/notifications'
import { pushConfig } from '../../lib/push'

const notifications = useNotifications()
onMounted(() => {
  notifications.start()
  pushConfig().catch(() => {})
})

const tabs = [
  { to: '/ledger', label: 'Cüzdan', icon: Wallet, match: (p) => p.startsWith('/ledger') },
  { to: '/birikim', label: 'Birikim', icon: PiggyBank, match: (p) => p.startsWith('/birikim') },
  { to: '/gruplar', label: 'Gruplar', icon: UsersRound, match: (p) => p.startsWith('/gruplar') || p.startsWith('/nests') },
  { to: '/profile', label: 'Profil', icon: User, match: (p) => p.startsWith('/profile') },
]
</script>

<template>
  <main class="min-h-dvh pb-[calc(4.75rem+env(safe-area-inset-bottom))]">
    <slot />
  </main>
  <nav
    aria-label="Ana menü"
    class="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)]"
  >
    <ul class="mx-auto flex max-w-md">
      <li v-for="tab in tabs" :key="tab.to" class="flex-1">
        <RouterLink
          :to="tab.to"
          class="flex h-[4.25rem] flex-col items-center justify-center gap-1 text-xs font-medium transition-colors"
          :class="tab.match($route.path) ? 'text-brand' : 'text-ink-3 hover:text-ink-2'"
          :aria-current="tab.match($route.path) ? 'page' : undefined"
        >
          <span
            class="relative grid h-7 w-14 place-items-center rounded-full transition-colors"
            :class="tab.match($route.path) && 'bg-brand-soft'"
          >
            <component :is="tab.icon" class="size-5" aria-hidden="true" />
          </span>
          {{ tab.label }}
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>
