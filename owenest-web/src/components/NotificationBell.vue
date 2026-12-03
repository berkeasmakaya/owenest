<script setup>
import { computed } from 'vue'
import { Bell } from '@lucide/vue'
import { useNotifications } from '../stores/notifications'

const notifications = useNotifications()
const label = computed(() => (notifications.unread ? `Bildirimler, ${notifications.unread} okunmamış` : 'Bildirimler'))
</script>

<template>
  <RouterLink
    to="/notifications"
    class="press relative inline-grid size-11 place-items-center rounded-xl text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink"
    :aria-label="label"
    :title="label"
  >
    <Bell class="size-5" aria-hidden="true" />
    <span
      v-if="notifications.unread"
      class="absolute top-1.5 right-1.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-neg px-1 text-[10px] leading-none font-semibold text-surface tabular ring-2 ring-bg"
      aria-hidden="true"
    >{{ notifications.unread > 99 ? '99+' : notifications.unread }}</span>
  </RouterLink>
</template>
