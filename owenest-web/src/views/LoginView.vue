<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../stores/auth'
import { errorText } from '../lib/api'
import AuthLayout from '../components/AuthLayout.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiInput from '../components/ui/UiInput.vue'

const auth = useAuth()
const route = useRoute()
const router = useRouter()
const form = reactive({ username: '', password: '' })
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await auth.login(form.username.trim(), form.password)
    const next = typeof route.query.next === 'string' && route.query.next.startsWith('/') ? route.query.next : '/'
    router.replace(next)
  } catch (err) {
    error.value = errorText(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthLayout title="Tekrar hoş geldin" subtitle="Hesabına kullanıcı adın ya da e-postanla gir.">
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <UiInput v-model="form.username" label="Kullanıcı adı veya e-posta" autocomplete="username" autocapitalize="none" required />
      <UiInput v-model="form.password" label="Şifre" type="password" autocomplete="current-password" required />
      <p v-if="error" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ error }}</p>
      <UiButton type="submit" block size="lg" :loading="busy" :disabled="!form.username || !form.password">Giriş yap</UiButton>
    </form>
    <p class="mt-6 text-center text-[15px] text-ink-2">
      Hesabın yok mu?
      <RouterLink to="/register" class="font-medium text-brand hover:underline">Kayıt ol</RouterLink>
    </p>
  </AuthLayout>
</template>
