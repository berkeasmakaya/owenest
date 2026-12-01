<script setup>
import { computed, ref } from 'vue'
import { CircleCheck, Download } from '@lucide/vue'
import { detectPlatform, useInstall } from '../composables/useInstall'
import UiButton from './ui/UiButton.vue'
import UiSegmented from './ui/UiSegmented.vue'

const { canPrompt, installed, prompt } = useInstall()
const platform = ref(detectPlatform())
const platforms = [
  { value: 'ios', label: 'iPhone' },
  { value: 'android', label: 'Android' },
  { value: 'desktop', label: 'Bilgisayar' },
]
const STEPS = {
  ios: [
    { title: 'Safari’de aç', text: 'Bu sayfayı Safari’de açtığından emin ol.' },
    { title: 'Paylaş’a dokun', text: 'Alttaki Paylaş düğmesine (yukarı oklu kare) dokun. Göremiyorsan adres çubuğundaki ••• menüsünü aç.' },
    { title: '“Ana Ekrana Ekle”yi seç', text: 'Listeyi aşağı kaydır. Çıkıyorsa “Web Uygulaması Olarak Aç” açık kalsın.' },
    { title: '“Ekle”ye dokun', text: 'Sağ üstteki Ekle’ye dokun. OweNest simgesi ana ekrana gelir.' },
    { title: 'Simgeden aç', text: 'Uygulamayı artık ana ekrandaki simgeden aç; bildirimler yalnızca orada çalışır.' },
  ],
  android: [
    { title: 'Chrome’da aç', text: 'Bu sayfayı Chrome’da açtığından emin ol.' },
    { title: 'Menüyü aç', text: 'Sağ üstteki ⋮ (üç nokta) menüsüne dokun.' },
    { title: '“Uygulamayı yükle”yi seç', text: 'Bazı telefonlarda adı “Ana ekrana ekle” olarak geçer.' },
    { title: '“Yükle”ye dokun', text: 'OweNest ana ekrana ve uygulama listesine eklenir.' },
  ],
  desktop: [
    { title: 'Chrome ya da Edge’de aç', text: 'Mac’te Safari kullanıyorsan menüden Dosya → Dock’a Ekle’yi seç.' },
    { title: 'Yükle simgesine tıkla', text: 'Adres çubuğunun sağındaki ekran ve ok simgesine tıkla ya da menüden “Yükle”yi seç.' },
    { title: '“Yükle”yi onayla', text: 'OweNest kendi penceresinde açılır, Dock’ta ya da Başlat menüsünde görünür.' },
  ],
}
const steps = computed(() => STEPS[platform.value])
const showPrompt = computed(() => canPrompt.value && platform.value === detectPlatform())

async function install() {
  await prompt()
}
</script>

<template>
  <div v-if="installed" class="flex items-center gap-3 text-[15px]">
    <CircleCheck class="size-5 shrink-0 text-pos" aria-hidden="true" />
    <p>OweNest bu cihazda uygulama olarak açık.</p>
  </div>
  <div v-else class="space-y-5">
    <div v-if="showPrompt" class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-brand-soft px-4 py-3">
      <p class="text-sm text-ink">Bu cihaza tek dokunuşla yükleyebilirsin.</p>
      <UiButton size="sm" :icon="Download" @click="install">Uygulamayı yükle</UiButton>
    </div>
    <UiSegmented v-model="platform" label="Cihaz" :options="platforms" />
    <ol class="space-y-4">
      <li v-for="(s, i) in steps" :key="s.title" class="flex gap-3">
        <span class="grid size-7 shrink-0 place-items-center rounded-full bg-surface-2 text-sm font-semibold text-ink tabular" aria-hidden="true">{{ i + 1 }}</span>
        <div class="min-w-0 pt-0.5">
          <p class="text-[15px] font-medium text-ink">{{ s.title }}</p>
          <p class="mt-0.5 text-sm text-ink-2">{{ s.text }}</p>
        </div>
      </li>
    </ol>
  </div>
</template>
