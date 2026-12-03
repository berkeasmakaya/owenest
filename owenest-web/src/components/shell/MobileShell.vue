<script setup>
import { onMounted } from 'vue'
import { Bell, House, PiggyBank, User, Wallet } from '@lucide/vue'
import { useNotifications } from '../../stores/notifications'
import UiBadge from '../ui/UiBadge.vue'

const notifications = useNotifications()
onMounted(() => notifications.start())

const tabs = [
  { to: '/', label: 'Gruplar', icon: House, match: (p) => p === '/' || p.startsWith('/nests') },
  { to: '/ledger', label: 'Cüzdan', icon: Wallet, match: (p) => p.startsWith('/ledger') },
  { to: '/birikim', label: 'Birikim', icon: PiggyBank, match: (p) => p.startsWith('/birikim') },
  { to: '/notifications', label: 'Bildirimler', icon: Bell, match: (p) => p.startsWith('/notifications'), badge: true },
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
            <UiBadge v-if="tab.badge" :count="notifications.unread" class="absolute -top-1.5 left-1/2 ml-1 ring-2 ring-surface" />
          </span>
          {{ tab.label }}
        </RouterLink>
      </li>
    </ul>
  </nav>
</template>
