<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuth } from '../stores/auth'
import { safeNext } from '../lib/api'
import AuthLayout from '../components/AuthLayout.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiInput from '../components/ui/UiInput.vue'

const auth = useAuth()
const route = useRoute()
const router = useRouter()
const next = safeNext(route.query.next)
const form = reactive({ username: '', display_name: '', email: '', password: '' })
const errors = ref({})
const general = ref('')
const busy = ref(false)

async function submit() {
  errors.value = {}
  general.value = ''
  busy.value = true
  try {
    await auth.register({ ...form, username: form.username.trim(), email: form.email.trim() })
    router.replace(next ?? '/profile')
  } catch (err) {
    errors.value = Object.fromEntries(Object.entries(err.fields ?? {}).map(([k, v]) => [k, [v].flat()[0]]))
    general.value = errors.value.non_field_errors || (Object.keys(errors.value).length ? '' : err.message)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthLayout
    compact
    title="Hesap oluştur"
    :subtitle="next?.startsWith('/join/') ? 'Hesabını oluştur, ardından seni davet edilen gruba ekleyelim.' : 'Bir dakikadan kısa sürer. Ardından evini ya da etkinliğini kur.'"
  >
    <form class="space-y-4" novalidate @submit.prevent="submit">
      <UiInput
        v-model="form.display_name"
        label="Adın"
        hint="Grup arkadaşların seni bu adla görür."
        autocomplete="name"
        :error="errors.display_name"
      />
      <UiInput
        v-model="form.username"
        label="Kullanıcı adı"
        autocomplete="username"
        autocapitalize="none"
        required
        :error="errors.username"
      />
      <UiInput v-model="form.email" label="E-posta" type="email" autocomplete="email" required :error="errors.email" />
      <UiInput
        v-model="form.password"
        label="Şifre"
        type="password"
        autocomplete="new-password"
        hint="En az 10 karakter."
        required
        :error="errors.password"
      />
      <p v-if="general" role="alert" class="rounded-xl bg-neg-soft px-3.5 py-2.5 text-sm text-neg">{{ general }}</p>
      <UiButton type="submit" block size="lg" :loading="busy">Hesap oluştur</UiButton>
    </form>
    <template #footer>
      <p class="text-center text-[15px] text-ink-2">
        Zaten hesabın var mı?
        <RouterLink :to="{ path: '/login', query: route.query }" class="font-medium text-brand hover:underline">Giriş yap</RouterLink>
      </p>
    </template>
  </AuthLayout>
</template>
