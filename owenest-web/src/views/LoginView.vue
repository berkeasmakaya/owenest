<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuth } from '../stores/auth'
import { errorText } from '../api'

const auth = useAuth()
const router = useRouter()
const form = ref({ username: '', password: '' })
const error = ref('')

async function submit() {
  error.value = ''
  try {
    await auth.login(form.value.username, form.value.password)
    router.push('/')
  } catch (err) {
    error.value = errorText(err)
  }
}
</script>

<template>
  <main class="flex min-h-dvh flex-col justify-center gap-6 px-6">
    <div class="text-center">
      <img src="/icon.svg" alt="" class="mx-auto h-16 w-16" />
      <h1 class="mt-3 text-2xl font-bold">OweNest</h1>
      <p class="text-slate-500">Kim kime ne kadar borçlu, tek bakışta.</p>
    </div>
    <form class="card space-y-4" @submit.prevent="submit">
      <div>
        <label class="label" for="u">Kullanıcı adı</label>
        <input id="u" v-model="form.username" class="input" autocomplete="username" required />
      </div>
      <div>
        <label class="label" for="p">Şifre</label>
        <input id="p" v-model="form.password" type="password" class="input" autocomplete="current-password" required />
      </div>
      <p v-if="error" class="text-sm text-red-600">{{ error }}</p>
      <button class="btn-primary w-full">Giriş yap</button>
    </form>
    <RouterLink to="/register" class="text-center text-sm text-brand-700">Hesabın yok mu? Kayıt ol</RouterLink>
  </main>
</template>
