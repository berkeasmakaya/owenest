<script setup>
import { ChevronLeft } from '@lucide/vue'
import { useRoute } from 'vue-router'
import { useBreakpoint } from '../composables/useBreakpoint'
import NotificationBell from './NotificationBell.vue'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  back: { type: [String, Object], default: null },
})
const { isDesktop } = useBreakpoint()
const route = useRoute()
</script>

<template>
  <header
    v-if="!isDesktop"
    class="sticky top-0 z-20 border-b border-line/0 bg-bg px-4 pt-[max(0.75rem,env(safe-area-inset-top))] pb-3"
  >
    <div class="flex min-h-11 items-center gap-1">
      <RouterLink
        v-if="back"
        :to="back"
        class="-ml-2 grid size-11 place-items-center rounded-xl text-ink-2 hover:bg-surface-2"
        aria-label="Geri"
      >
        <ChevronLeft class="size-6" aria-hidden="true" />
      </RouterLink>
      <div class="min-w-0 flex-1">
        <h1 class="truncate text-[22px] leading-tight font-semibold tracking-tight text-ink">{{ title }}</h1>
        <p v-if="subtitle" class="truncate text-sm text-ink-2">{{ subtitle }}</p>
      </div>
      <div class="flex items-center gap-1"><slot name="actions" /><NotificationBell v-if="route.path !== '/notifications'" class="-mr-2" /></div>
    </div>
  </header>
  <header v-else class="flex items-end gap-4 px-10 pt-10 pb-6">
    <div class="min-w-0 flex-1">
      <RouterLink v-if="back" :to="back" class="mb-2 inline-flex items-center gap-1 text-sm text-ink-2 hover:text-ink">
        <ChevronLeft class="size-4" aria-hidden="true" />Geri
      </RouterLink>
      <h1 class="truncate text-[28px] leading-tight font-semibold tracking-tight text-ink">{{ title }}</h1>
      <p v-if="subtitle" class="mt-1 text-[15px] text-ink-2">{{ subtitle }}</p>
    </div>
    <div class="flex items-center gap-2"><slot name="actions" /><NotificationBell v-if="route.path !== '/notifications'" /></div>
  </header>
</template>
