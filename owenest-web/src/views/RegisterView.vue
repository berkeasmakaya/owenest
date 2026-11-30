<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '../stores/auth'
import { errorText } from '../api'

const auth = useAuth()
const router = useRouter()
const form = ref({ username: '', display_name: '', email: '', password: '' })
const error = ref('')

async function submit() {
  error.value = ''
  try {
    await auth.register(form.value)
    router.push('/profile')
  } catch (err) {
    error.value = errorText(err)
  }
}
</script>

<template>
  <main class="flex min-h-dvh flex-col justify-center gap-6 px-6">
    <h1 class="text-center text-2xl font-bold">Kayıt ol</h1>
    <form class="card space-y-4" @submit.prevent="submit">
      <div>
        <label class="label" for="u">Kullanıcı adı</label>
        <input id="u" v-model="form.username" class="input" autocomplete="username" required />
      </div>
      <div>
        <label class="label" for="d">Görünen ad</label>
        <input id="d" v-model="form.display_name" class="input" placeholder="Örn. Berke" />
      </div>
      <div>
        <label class="label" for="e">E-posta</label>
        <input id="e" v-model="form.email" type="email" class="input" autocomplete="email" />
      </div>
      <div>
        <label class="label" for="p">Şifre</label>
        <input id="p" v-model="form.password" type="password" class="input" autocomplete="new-password" required />
      </div>
      <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
      <button class="btn-primary w-full">Hesap oluştur</button>
    </form>
    <RouterLink to="/login" class="text-center text-sm text-brand-700">Zaten hesabın var mı? Giriş yap</RouterLink>
  </main>
</template>
