<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useBreakpoint } from './composables/useBreakpoint'
import DesktopShell from './components/shell/DesktopShell.vue'
import MobileShell from './components/shell/MobileShell.vue'
import UiConfirmHost from './components/ui/UiConfirmHost.vue'
import UiToastHost from './components/ui/UiToastHost.vue'

const route = useRoute()
const { isDesktop } = useBreakpoint()
const shell = computed(() => {
  if (!route.matched.length || route.meta.guest) return null
  return isDesktop.value ? DesktopShell : MobileShell
})
</script>

<template>
  <component :is="shell" v-if="shell">
    <RouterView />
  </component>
  <RouterView v-else />
  <UiToastHost />
  <UiConfirmHost />
</template>
