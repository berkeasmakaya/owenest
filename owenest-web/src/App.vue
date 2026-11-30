<script setup>
import { useAuth } from './stores/auth'

const auth = useAuth()
const tabs = [
  { to: '/', label: 'Gruplar', icon: 'M3 10.5 12 3l9 7.5V21H3z' },
  { to: '/ledger', label: 'Cüzdan', icon: 'M3 7h18v12H3zM3 7l2-3h14l2 3M16 13h2' },
  { to: '/profile', label: 'Profil', icon: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM4 21a8 8 0 0 1 16 0' },
]
</script>

<template>
  <div class="mx-auto min-h-dvh max-w-xl pb-24">
    <RouterView />
  </div>
  <nav
    v-if="auth.user"
    class="fixed inset-x-0 bottom-0 border-t border-slate-200 bg-white/95 pb-[env(safe-area-inset-bottom)] backdrop-blur"
  >
    <div class="mx-auto flex max-w-xl">
      <RouterLink
        v-for="tab in tabs"
        :key="tab.to"
        :to="tab.to"
        class="flex flex-1 flex-col items-center gap-1 py-2.5 text-xs text-slate-500"
        exact-active-class="text-brand-700 font-semibold"
      >
        <svg class="h-6 w-6" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" viewBox="0 0 24 24">
          <path :d="tab.icon" />
        </svg>
        {{ tab.label }}
      </RouterLink>
    </div>
  </nav>
</template>
