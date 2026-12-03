<script setup>
import { computed, onMounted } from 'vue'
import { ChevronRight, UsersRound } from '@lucide/vue'
import { useNests } from '../../stores/nests'
import UiMoney from '../ui/UiMoney.vue'

const nests = useNests()
const open = computed(() => nests.active.filter((n) => Number(n.my_net) !== 0).sort((a, b) => Number(a.my_net) - Number(b.my_net)))

onMounted(() => nests.load({ force: true }).catch(() => {}))
defineExpose({ load: () => nests.load({ force: true }).catch(() => {}) })
</script>

<template>
  <section v-if="open.length" aria-label="Gruplardaki durumun" class="rounded-2xl border border-line bg-surface p-4 shadow-1">
    <h2 class="mb-1 flex items-center gap-2 text-sm font-medium text-ink-2"><UsersRound class="size-4" aria-hidden="true" />Gruplardaki durumun</h2>
    <ul class="divide-y divide-line">
      <li v-for="n in open" :key="n.id">
        <RouterLink :to="`/nests/${n.id}`" class="-mx-2 flex items-center gap-3 rounded-lg px-2 py-2.5 hover:bg-surface-2">
          <span class="min-w-0 flex-1">
            <span class="block truncate font-medium">{{ n.name }}</span>
            <span class="block text-sm text-ink-3">{{ Number(n.my_net) < 0 ? 'Payını ödemen gerekiyor' : 'Sana ödenecek' }}</span>
          </span>
          <UiMoney :value="n.my_net" :currency="n.currency" tone abs class="font-semibold" />
          <ChevronRight class="size-4 text-ink-3" aria-hidden="true" />
        </RouterLink>
      </li>
    </ul>
  </section>
</template>
