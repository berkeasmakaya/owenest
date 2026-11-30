<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { api, errorText } from '../api'

const router = useRouter()
const nests = ref([])
const mode = ref(null) // 'create' | 'join' | null
const form = ref({ name: '', kind: 'home', currency: 'TRY' })
const inviteCode = ref('')
const error = ref('')

async function load() {
  nests.value = await api('/nests/')
}

async function create() {
  try {
    const nest = await api('/nests/', { method: 'POST', body: form.value })
    router.push(`/nests/${nest.id}`)
  } catch (err) {
    error.value = errorText(err)
  }
}

async function join() {
  try {
    const nest = await api('/nests/join/', { method: 'POST', body: { invite_code: inviteCode.value } })
    router.push(`/nests/${nest.id}`)
  } catch {
    error.value = 'Davet kodu bulunamadı.'
  }
}

onMounted(load)
</script>

<template>
  <main class="space-y-4 p-4">
    <header class="flex items-center justify-between pt-2">
      <h1 class="text-2xl font-bold">Gruplarım</h1>
      <div class="flex gap-2">
        <button class="btn-ghost text-sm" @click="mode = mode === 'join' ? null : 'join'">Katıl</button>
        <button class="btn-primary text-sm" @click="mode = mode === 'create' ? null : 'create'">+ Yeni</button>
      </div>
    </header>

    <form v-if="mode === 'create'" class="card space-y-3" @submit.prevent="create">
      <input v-model="form.name" class="input" placeholder="Örn. Kadıköy evi, Kapadokya gezisi" required />
      <div class="grid grid-cols-2 gap-2">
        <button
          v-for="k in [{ v: 'home', t: '🏠 Ev' }, { v: 'event', t: '🎉 Etkinlik' }]"
          :key="k.v"
          type="button"
          class="btn"
          :class="form.kind === k.v ? 'bg-brand-700 text-white' : 'bg-slate-100'"
          @click="form.kind = k.v"
        >
          {{ k.t }}
        </button>
      </div>
      <button class="btn-primary w-full">Oluştur</button>
    </form>

    <form v-if="mode === 'join'" class="card space-y-3" @submit.prevent="join">
      <input v-model="inviteCode" class="input" placeholder="Davet kodu" required />
      <button class="btn-primary w-full">Gruba katıl</button>
    </form>

    <p v-if="error" class="text-sm text-red-600">{{ error }}</p>

    <RouterLink v-for="nest in nests" :key="nest.id" :to="`/nests/${nest.id}`" class="card flex items-center gap-3">
      <span class="grid h-11 w-11 place-items-center rounded-xl bg-brand-50 text-xl">{{ nest.kind === 'home' ? '🏠' : '🎉' }}</span>
      <div class="flex-1">
        <p class="font-semibold">{{ nest.name }}</p>
        <p class="text-sm text-slate-500">{{ nest.members.length }} üye</p>
      </div>
      <span class="text-slate-400">›</span>
    </RouterLink>

    <p v-if="!nests.length && !mode" class="card text-center text-slate-500">
      Henüz bir grubun yok. Evin için bir grup oluştur ya da arkadaşının davet koduyla katıl.
    </p>
  </main>
</template>
