<script setup>
import { MapPinOff } from '@lucide/vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
</script>

<template>
  <div class="grid min-h-[70dvh] place-items-center">
    <UiEmpty :icon="MapPinOff" title="Bu sayfa yok" text="Aradığın sayfa taşınmış ya da hiç var olmamış olabilir.">
      <UiButton to="/">Ana sayfaya dön</UiButton>
    </UiEmpty>
  </div>
</template>
