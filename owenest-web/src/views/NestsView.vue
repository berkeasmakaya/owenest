<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { onSync } from '../lib/sync'
import { ChevronRight, CloudOff, House, Plus, Tent, Ticket, UsersRound } from '@lucide/vue'
import { useAuth } from '../stores/auth'
import { useNests } from '../stores/nests'
import { useBreakpoint } from '../composables/useBreakpoint'
import NestFormOverlay from '../components/NestFormOverlay.vue'
import PageHeader from '../components/PageHeader.vue'
import UiAvatar from '../components/ui/UiAvatar.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiEmpty from '../components/ui/UiEmpty.vue'
import UiMoney from '../components/ui/UiMoney.vue'
import UiSkeleton from '../components/ui/UiSkeleton.vue'

const auth = useAuth()
const nests = useNests()
const route = useRoute()
const router = useRouter()
const { isDesktop } = useBreakpoint()
const overlay = ref(null)

const firstName = computed(() => auth.user.label.split(' ')[0])
const totals = computed(() => Object.entries(nests.totals).filter(([, t]) => t.owed || t.owe))
const settled = computed(() => !totals.value.length)
const multiCurrency = computed(() => totals.value.length > 1)
const mixedCurrencies = computed(() => new Set(nests.items.map((n) => n.currency)).size > 1)
// The group with the largest open balance; one tap to settle it.
const focus = computed(() => {
  const open = nests.items.filter((n) => Number(n.my_net) !== 0)
  if (!open.length) return null
  const nest = open.reduce((a, b) => (Math.abs(b.my_net) > Math.abs(a.my_net) ? b : a))
  return { nest, owe: Number(nest.my_net) < 0 }
})

function verdict(t) {
  const net = t.owed - t.owe
  if (net > 0) return { label: 'Toplamda', word: 'alacaklısın' }
  if (net < 0) return { label: 'Toplamda', word: 'borçlusun' }
  return { label: 'Toplamda', word: 'denk' }
}
function status(net) {
  return Number(net) > 0 ? 'alacağın' : 'borcun'
}
const isZero = (net) => !Number(net)
function open(mode) {
  overlay.value = mode
}
watch(
  () => route.query.yeni,
  (value) => value === 'grup' && open('create'),
  { immediate: true },
)
watch(overlay, (value) => {
  if (!value && route.query.yeni) router.replace({ query: {} })
})
onMounted(() => nests.load({ force: nests.loaded }).catch(() => {}))
onSync(() => nests.load({ force: true }).catch(() => {}))
</script>

<template>
  <PageHeader :title="isDesktop ? 'Genel bakış' : `Merhaba, ${firstName}`" :subtitle="isDesktop ? `Merhaba ${firstName}, gruplarındaki durumun.` : ''">
    <template #actions>
      <template v-if="isDesktop">
        <UiButton variant="secondary" :icon="Ticket" @click="open('join')">Davet koduyla katıl</UiButton>
        <UiButton :icon="Plus" @click="open('create')">Yeni grup</UiButton>
      </template>
      <button
        v-else
        type="button"
        class="press grid size-11 cursor-pointer place-items-center rounded-xl bg-brand-soft text-brand"
        aria-label="Grup kur"
        title="Grup kur"
        @click="open('create')"
      >
        <Plus class="size-5" aria-hidden="true" />
      </button>
    </template>
  </PageHeader>

  <div class="px-4 lg:px-10 lg:pb-12">
    <!-- Summary -->
    <section aria-label="Toplam durum" class="rounded-2xl border border-line bg-surface shadow-1">
      <template v-if="!nests.loaded">
        <div class="grid grid-cols-2 gap-4 p-5"><UiSkeleton class="h-14" /><UiSkeleton class="h-14" /></div>
      </template>
      <div v-else-if="settled" class="flex items-center gap-3 p-5 text-[15px] text-ink-2">
        <span class="grid size-10 shrink-0 place-items-center rounded-full bg-pos-soft text-pos"><UsersRound class="size-5" aria-hidden="true" /></span>
        Tüm gruplarında hesaplar kapalı. Kimseye borcun yok, kimseden alacağın yok.
      </div>
      <div v-else class="divide-y divide-line">
        <div
          v-for="[currency, t] in totals"
          :key="currency"
          class="flex flex-col gap-3 p-5 lg:flex-row lg:items-end lg:justify-between lg:gap-8 lg:p-6"
        >
          <div>
            <p class="text-sm text-ink-2">
              {{ verdict(t).label }}<span v-if="multiCurrency" class="text-ink-3"> · {{ currency }}</span>
            </p>
            <p class="mt-1 text-[30px] leading-9 font-semibold tracking-tight lg:text-4xl lg:leading-11">
              <UiMoney :value="t.owed - t.owe" :currency="currency" tone abs />
              <span class="ml-2 text-lg font-medium text-ink-2 lg:text-xl">{{ verdict(t).word }}</span>
            </p>
          </div>
          <dl class="-mx-5 -mb-5 grid grid-cols-2 divide-x divide-line border-t border-line text-sm lg:m-0 lg:flex lg:gap-6 lg:divide-x-0 lg:border-0">
            <div class="px-5 py-3.5 lg:p-0">
              <dt class="text-ink-3">Alacakların</dt>
              <dd class="mt-0.5 text-[15px] font-medium text-ink"><UiMoney :value="t.owed" :currency="currency" /></dd>
            </div>
            <div class="px-5 py-3.5 lg:p-0">
              <dt class="text-ink-3">Borçların</dt>
              <dd class="mt-0.5 text-[15px] font-medium text-ink"><UiMoney :value="t.owe" :currency="currency" /></dd>
            </div>
          </dl>
        </div>
        <RouterLink
          v-if="focus && !isDesktop"
          :to="`/nests/${focus.nest.id}`"
          class="flex items-center gap-3 px-5 py-3.5 active:bg-surface-2"
        >
          <span class="min-w-0 flex-1">
            <span class="block text-[15px] font-medium text-brand">{{ focus.owe ? 'Ödeşmeye git' : 'Alacaklarını gör' }}</span>
            <span class="block truncate text-sm text-ink-3">{{ focus.nest.name }}</span>
          </span>
          <ChevronRight class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
        </RouterLink>
      </div>
    </section>

    <div class="mt-7 mb-2 flex min-h-11 items-center justify-between">
      <h2 class="text-[15px] font-semibold text-ink">Grupların</h2>
      <UiButton v-if="!isDesktop" variant="ghost" :icon="Ticket" class="-mr-3 px-3" @click="open('join')">Koda katıl</UiButton>
    </div>

    <div v-if="nests.failed" class="rounded-2xl border border-line bg-surface">
      <UiEmpty :icon="CloudOff" title="Gruplar yüklenemedi" text="Bağlantını kontrol edip tekrar dene.">
        <UiButton variant="secondary" @click="nests.load({ force: true }).catch(() => {})">Tekrar dene</UiButton>
      </UiEmpty>
    </div>
    <div v-else-if="!nests.loaded" class="space-y-2"><UiSkeleton v-for="i in 3" :key="i" class="h-16" /></div>

    <div v-else-if="!nests.items.length" class="rounded-2xl border border-dashed border-line bg-surface">
      <UiEmpty :icon="House" title="Henüz bir grubun yok" text="Ev arkadaşınla ya da bir etkinlik için grup kur, sonra davet kodunu paylaş.">
        <UiButton :icon="Plus" @click="open('create')">Grup kur</UiButton>
        <UiButton variant="secondary" :icon="Ticket" @click="open('join')">Koda katıl</UiButton>
      </UiEmpty>
    </div>

    <!-- Mobile: list -->
    <ul v-else-if="!isDesktop" class="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
      <li v-for="nest in nests.items" :key="nest.id">
        <RouterLink :to="`/nests/${nest.id}`" class="flex items-center gap-3 px-4 py-3.5 active:bg-surface-2">
          <span class="grid size-11 shrink-0 place-items-center rounded-xl bg-surface-2 text-ink-2">
            <component :is="nest.kind === 'home' ? House : Tent" class="size-5" aria-hidden="true" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block truncate text-[16px] font-medium text-ink">{{ nest.name }}</span>
            <span class="mt-1 flex items-center gap-2 text-sm text-ink-3">
              <span class="flex -space-x-1.5">
                <UiAvatar v-for="m in nest.members.slice(0, 4)" :key="m.id" :name="m.label" :seed="m.id" size="xs" />
              </span>
              {{ nest.members.length }} kişi<template v-if="mixedCurrencies">, {{ nest.currency }}</template>
            </span>
          </span>
          <span v-if="isZero(nest.my_net)" class="text-sm text-ink-3">Açık hesap yok</span>
          <span v-else class="text-right">
            <UiMoney :value="nest.my_net" :currency="nest.currency" tone abs class="block text-[15px] font-semibold" />
            <span class="block text-xs text-ink-3">{{ status(nest.my_net) }}</span>
          </span>
          <ChevronRight class="size-4 shrink-0 text-ink-3" aria-hidden="true" />
        </RouterLink>
      </li>
    </ul>

    <!-- Desktop: table -->
    <div v-else class="overflow-hidden rounded-2xl border border-line bg-surface shadow-1">
      <table class="w-full text-left text-[15px]">
        <thead class="border-b border-line text-[13px] text-ink-3">
          <tr>
            <th scope="col" class="px-5 py-3 font-medium">Grup</th>
            <th scope="col" class="px-5 py-3 font-medium">Üyeler</th>
            <th scope="col" class="px-5 py-3 font-medium">Para birimi</th>
            <th scope="col" class="px-5 py-3 text-right font-medium">Durumun</th>
          </tr>
        </thead>
        <tbody class="divide-y divide-line">
          <tr
            v-for="nest in nests.items"
            :key="nest.id"
            class="cursor-pointer transition-colors hover:bg-surface-2"
            @click="router.push(`/nests/${nest.id}`)"
          >
            <td class="px-5 py-3.5">
              <RouterLink :to="`/nests/${nest.id}`" class="flex items-center gap-3 font-medium text-ink" @click.stop>
                <component :is="nest.kind === 'home' ? House : Tent" class="size-[18px] text-ink-3" aria-hidden="true" />
                {{ nest.name }}
              </RouterLink>
            </td>
            <td class="px-5 py-3.5">
              <span class="flex items-center gap-1">
                <UiAvatar v-for="m in nest.members.slice(0, 4)" :key="m.id" :name="m.label" :seed="m.id" size="sm" :title="m.label" />
                <span v-if="nest.members.length > 4" class="ml-2 text-sm text-ink-3">+{{ nest.members.length - 4 }}</span>
              </span>
            </td>
            <td class="px-5 py-3.5 text-ink-2">{{ nest.currency }}</td>
            <td class="px-5 py-3.5 text-right">
              <span v-if="isZero(nest.my_net)" class="text-sm text-ink-3">Açık hesap yok</span>
              <template v-else>
                <UiMoney :value="nest.my_net" :currency="nest.currency" tone abs class="font-semibold" />
                <span class="ml-2 text-sm text-ink-3">{{ status(nest.my_net) }}</span>
              </template>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>

  <NestFormOverlay :open="overlay === 'create'" mode="create" @update:open="(v) => !v && (overlay = null)" />
  <NestFormOverlay :open="overlay === 'join'" mode="join" @update:open="(v) => !v && (overlay = null)" />
</template>
