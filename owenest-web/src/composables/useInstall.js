import { ref } from 'vue'

// Captured early; Chrome fires it once per page load.
const deferred = ref(null)
const standalone = ref(false)

if (typeof window !== 'undefined') {
  const mq = window.matchMedia('(display-mode: standalone)')
  standalone.value = mq.matches || navigator.standalone === true
  mq.addEventListener?.('change', (e) => (standalone.value = e.matches))
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault()
    deferred.value = e
  })
  window.addEventListener('appinstalled', () => {
    deferred.value = null
    standalone.value = true
  })
}

export function detectPlatform() {
  const ua = navigator.userAgent
  if (/iPad|iPhone|iPod/.test(ua) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)) return 'ios'
  if (/Android/.test(ua)) return 'android'
  return 'desktop'
}

export function useInstall() {
  async function prompt() {
    const e = deferred.value
    if (!e) return false
    deferred.value = null
    await e.prompt()
    return (await e.userChoice).outcome === 'accepted'
  }
  return { canPrompt: deferred, installed: standalone, prompt }
}
