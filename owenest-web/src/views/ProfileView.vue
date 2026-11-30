<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '../stores/auth'
import { errorText } from '../api'

const auth = useAuth()
const router = useRouter()
const form = ref({
  display_name: auth.user.display_name,
  email: auth.user.email,
  iban: auth.user.iban,
  iban_holder: auth.user.iban_holder,
})
const message = ref('')

async function save() {
  try {
    await auth.update(form.value)
    message.value = 'Kaydedildi ✓'
  } catch (err) {
    message.value = errorText(err)
  }
}

async function logout() {
  await auth.logout()
  router.push('/login')
}
</script>

<template>
  <main class="space-y-4 p-4">
    <h1 class="pt-2 text-2xl font-bold">Profil</h1>
    <form class="card space-y-4" @submit.prevent="save">
      <div>
        <label class="label" for="d">Görünen ad</label>
        <input id="d" v-model="form.display_name" class="input" />
      </div>
      <div>
        <label class="label" for="e">E-posta</label>
        <input id="e" v-model="form.email" type="email" class="input" />
      </div>
      <div>
        <label class="label" for="i">IBAN</label>
        <input id="i" v-model="form.iban" class="input font-mono" placeholder="TR00 0000 0000 0000 0000 0000 00" />
        <p class="mt-1 text-xs text-slate-500">Grup arkadaşların sana ödeme yaparken bunu kopyalayabilir.</p>
      </div>
      <div>
        <label class="label" for="h">Hesap sahibi adı</label>
        <input id="h" v-model="form.iban_holder" class="input" placeholder="Bankadaki ad soyad" />
      </div>
      <p v-if="message" class="text-sm text-slate-600">{{ message }}</p>
      <button class="btn-primary w-full">Kaydet</button>
    </form>
    <button class="btn-ghost w-full" @click="logout">Çıkış yap</button>
  </main>
</template>
