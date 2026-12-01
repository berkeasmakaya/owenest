<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { LogOut, Monitor, Moon, Sun } from '@lucide/vue'
import { useAuth } from '../stores/auth'
import { useNests } from '../stores/nests'
import { useNotifications } from '../stores/notifications'
import { errorText } from '../lib/api'
import { formatIban, isValidIban } from '../lib/format'
import { theme } from '../composables/useTheme'
import { toast } from '../composables/useToast'
import { confirm } from '../composables/useConfirm'
import PageHeader from '../components/PageHeader.vue'
import InstallGuide from '../components/InstallGuide.vue'
import NotificationSettings from '../components/NotificationSettings.vue'
import SettingsSection from '../components/SettingsSection.vue'
import UiAvatar from '../components/ui/UiAvatar.vue'
import UiButton from '../components/ui/UiButton.vue'
import UiInput from '../components/ui/UiInput.vue'
import UiSegmented from '../components/ui/UiSegmented.vue'

const auth = useAuth()
const nests = useNests()
const router = useRouter()

const profile = reactive({ display_name: auth.user.display_name })
const payment = reactive({ iban: formatIban(auth.user.iban), iban_holder: auth.user.iban_holder })
const password = reactive({ current_password: '', new_password: '' })
const errors = reactive({ profile: {}, payment: {}, password: {} })
const busy = reactive({ profile: false, payment: false, password: false })
const ibanTouched = ref(false)

const ibanError = computed(() => {
  const raw = payment.iban.replace(/\s/g, '')
  if (!raw || !ibanTouched.value) return errors.payment.iban ?? ''
  return isValidIban(raw) ? '' : 'Bu IBAN doğrulanamadı. Harfleri ve rakamları kontrol et.'
})
const paymentDirty = computed(
  () => payment.iban.replace(/\s/g, '') !== auth.user.iban || payment.iban_holder.trim() !== auth.user.iban_holder,
)
const themes = [
  { value: 'system', label: 'Sistem', icon: Monitor },
  { value: 'light', label: 'Açık', icon: Sun },
  { value: 'dark', label: 'Koyu', icon: Moon },
]

function onIbanInput(event) {
  payment.iban = formatIban(event.target.value.toUpperCase().replace(/[^A-Z0-9]/g, '')).slice(0, 42)
}

async function save(section, payload, message) {
  errors[section] = {}
  busy[section] = true
  try {
    await payload()
    toast(message, { tone: 'success' })
    return true
  } catch (err) {
    errors[section] = Object.fromEntries(Object.entries(err.fields ?? {}).map(([k, v]) => [k, [v].flat()[0]]))
    if (!Object.keys(errors[section]).length) toast(errorText(err), { tone: 'error' })
    return false
  } finally {
    busy[section] = false
  }
}

const saveProfile = () => save('profile', () => auth.update({ display_name: profile.display_name.trim() }), 'Profil güncellendi')
const savePayment = () => {
  ibanTouched.value = true
  if (ibanError.value) return
  return save(
    'payment',
    () => auth.update({ iban: payment.iban.replace(/\s/g, ''), iban_holder: payment.iban_holder.trim() }),
    'Ödeme bilgilerin kaydedildi',
  )
}
async function savePassword() {
  const ok = await save('password', () => auth.changePassword({ ...password }), 'Şifren değiştirildi')
  if (ok) Object.assign(password, { current_password: '', new_password: '' })
}

async function logout() {
  if (!(await confirm({ title: 'Çıkış yapılsın mı?', body: 'Tekrar girmek için şifreni kullanman gerekecek.', action: 'Çıkış yap' }))) return
  await auth.logout()
  nests.reset()
  useNotifications().stop()
  router.replace('/login')
}
</script>

<template>
  <PageHeader title="Profil" subtitle="Hesabın, ödeme bilgilerin ve tercihlerin." />

  <div class="space-y-8 px-4 pb-10 lg:max-w-5xl lg:space-y-10 lg:px-10">
    <div class="flex items-center gap-4 px-1">
      <UiAvatar :name="auth.user.label" :seed="auth.user.id" size="lg" />
      <div class="min-w-0">
        <p class="truncate text-lg font-semibold text-ink">{{ auth.user.label }}</p>
        <p class="truncate text-sm text-ink-2">@{{ auth.user.username }} · {{ auth.user.email }}</p>
      </div>
    </div>

    <SettingsSection title="Profil" description="Grup arkadaşların seni bu adla görür.">
      <form class="space-y-4" @submit.prevent="saveProfile">
        <UiInput v-model="profile.display_name" label="Görünen ad" maxlength="60" autocomplete="name" :error="errors.profile.display_name" />
        <div class="flex justify-end">
          <UiButton type="submit" :loading="busy.profile" :disabled="profile.display_name === auth.user.display_name">Kaydet</UiButton>
        </div>
      </form>
    </SettingsSection>

    <SettingsSection title="Ödeme bilgileri" description="Sana borcu olanlar bu IBAN'ı tek dokunuşla kopyalar. Sadece ortak gruplarındaki kişiler görür.">
      <form class="space-y-4" @submit.prevent="savePayment">
        <UiInput
          :model-value="payment.iban"
          label="IBAN"
          placeholder="TR00 0000 0000 0000 0000 0000 00"
          inputmode="text"
          autocapitalize="characters"
          autocomplete="off"
          spellcheck="false"
          class="font-medium tracking-wide"
          :error="ibanError"
          @input="onIbanInput"
          @blur="ibanTouched = true"
        />
        <UiInput v-model="payment.iban_holder" label="Hesap sahibinin adı" hint="Bankada görünen ad soyad." maxlength="80" :error="errors.payment.iban_holder" />
        <div class="flex justify-end">
          <UiButton type="submit" :loading="busy.payment" :disabled="!paymentDirty">Kaydet</UiButton>
        </div>
      </form>
    </SettingsSection>

    <SettingsSection title="Şifre" description="En az 10 karakter. Tahmin edilmesi zor bir cümle iyi bir seçimdir.">
      <form class="space-y-4" @submit.prevent="savePassword">
        <UiInput v-model="password.current_password" label="Mevcut şifre" type="password" autocomplete="current-password" :error="errors.password.current_password" />
        <UiInput v-model="password.new_password" label="Yeni şifre" type="password" autocomplete="new-password" :error="errors.password.new_password" />
        <div class="flex justify-end">
          <UiButton type="submit" :loading="busy.password" :disabled="!password.current_password || !password.new_password">Şifreyi değiştir</UiButton>
        </div>
      </form>
    </SettingsSection>

    <SettingsSection id="yukle" title="Uygulamayı yükle" description="Ana ekrandan tek dokunuşla aç; telefonda anlık bildirimler için gerekli.">
      <InstallGuide />
    </SettingsSection>

    <SettingsSection title="Bildirimler" description="Hangi gelişmelerden haberdar olmak istediğini seç.">
      <NotificationSettings />
    </SettingsSection>

    <SettingsSection title="Görünüm" description="Açık, koyu ya da cihazının ayarı.">
      <UiSegmented v-model="theme" label="Tema" :options="themes" />
    </SettingsSection>

    <div class="flex justify-start px-1 lg:pl-[18.5rem]">
      <UiButton variant="ghost" :icon="LogOut" class="text-neg hover:text-neg" @click="logout">Çıkış yap</UiButton>
    </div>
  </div>
</template>
