<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { Crown, LogOut, UserMinus } from '@lucide/vue'
import { api, errorText } from '../../lib/api'
import { formatMoney } from '../../lib/format'
import { confirm } from '../../composables/useConfirm'
import { toast } from '../../composables/useToast'
import { useNests } from '../../stores/nests'
import UiAvatar from '../ui/UiAvatar.vue'
import UiButton from '../ui/UiButton.vue'

const props = defineProps({
  nest: { type: Object, required: true },
  balances: { type: Object, required: true },
  meId: { type: Number, required: true },
})
const emit = defineEmits(['changed'])
const router = useRouter()
const nests = useNests()

const isOwner = computed(() => props.nest.owner_id === props.meId)
const netOf = (id) => Number(props.balances.members.find((m) => m.user.id === id)?.net ?? 0)
const status = (id) => {
  const n = netOf(id)
  if (!n) return 'ödeşmiş'
  return `${formatMoney(Math.abs(n), props.nest.currency)} ${n > 0 ? 'alacaklı' : 'borçlu'}`
}

async function act(path, body, { title, text, action, done, danger = false }) {
  if (!(await confirm({ title, body: text, action, danger }))) return
  try {
    await api(`/nests/${props.nest.id}/${path}/`, { method: 'POST', body })
    toast(done, { tone: 'success' })
    return true
  } catch (err) {
    toast(errorText(err), { tone: 'error' })
  }
}

async function makeOwner(m) {
  const ok = await act('transfer_ownership', { user: m.id }, {
    title: `${m.label} grup sahibi olsun mu?`,
    text: 'Grup ayarlarını ve üyeleri o yönetecek; sen normal üye olacaksın.',
    action: 'Sahipliği devret',
    done: 'Sahiplik devredildi',
  })
  if (ok) emit('changed')
}
async function remove(m) {
  const ok = await act('remove_member', { user: m.id }, {
    title: `${m.label} gruptan çıkarılsın mı?`,
    text: 'Geçmiş harcamaları kalır. Açık borcu ya da alacağı varsa çıkarılamaz.',
    action: 'Çıkar',
    danger: true,
    done: 'Üye çıkarıldı',
  })
  if (ok) emit('changed')
}
async function leave() {
  const ok = await act('leave', undefined, {
    title: 'Gruptan ayrılmak istiyor musun?',
    text: 'Tekrar katılmak için davet linki gerekir. Açık borcun ya da alacağın varsa ayrılamazsın.',
    action: 'Ayrıl',
    danger: true,
    done: 'Gruptan ayrıldın',
  })
  if (ok) {
    await nests.load({ force: true }).catch(() => {})
    router.replace('/gruplar')
  }
}
</script>

<template>
  <div>
    <ul class="divide-y divide-line">
      <li v-for="m in nest.members" :key="m.id" class="flex items-center gap-3 py-2.5">
        <UiAvatar :name="m.label" :seed="m.id" />
        <div class="min-w-0 flex-1">
          <p class="flex items-center gap-1.5 truncate font-medium">
            {{ m.id === meId ? `${m.label} (sen)` : m.label }}
            <Crown v-if="m.id === nest.owner_id" class="size-4 shrink-0 text-warn" aria-label="Grup sahibi" />
          </p>
          <p class="text-sm text-ink-3">
            {{ status(m.id) }}
            <template v-if="!m.iban">
              ·
              <RouterLink v-if="m.id === meId" to="/profile" class="font-medium text-brand underline">IBAN ekle</RouterLink>
              <template v-else>IBAN yok</template>
            </template>
          </p>
        </div>
        <div v-if="isOwner && m.id !== meId" class="flex">
          <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-ink" :aria-label="`${m.label} grup sahibi yap`" :title="'Sahip yap'" @click="makeOwner(m)">
            <Crown class="size-4" aria-hidden="true" />
          </button>
          <button type="button" class="grid size-10 cursor-pointer place-items-center rounded-lg text-ink-3 hover:bg-surface-2 hover:text-neg" :aria-label="`${m.label} gruptan çıkar`" :title="'Gruptan çıkar'" @click="remove(m)">
            <UserMinus class="size-4" aria-hidden="true" />
          </button>
        </div>
      </li>
    </ul>
    <UiButton v-if="!isOwner" variant="ghost" size="sm" :icon="LogOut" class="mt-2 text-neg hover:text-neg" @click="leave">Gruptan ayrıl</UiButton>
  </div>
</template>
