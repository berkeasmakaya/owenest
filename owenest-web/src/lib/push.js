import { api } from './api'

const TOKEN_KEY = 'owenest.push-token'

function storedToken() {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}
function storeToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    /* storage blocked */
  }
}

const CONFIG_KEY = 'owenest.push-config'
let configPromise = null

// Cached in memory and storage so the switch is usable instantly.
export function pushConfig({ fresh = false } = {}) {
  if (!configPromise || fresh) {
    configPromise = api('/notifications/push-config/').then((c) => {
      try {
        localStorage.setItem(CONFIG_KEY, JSON.stringify(c))
      } catch {
        /* storage blocked */
      }
      return c
    })
    configPromise.catch(() => (configPromise = null))
  }
  return configPromise
}
function cachedConfig() {
  try {
    return JSON.parse(localStorage.getItem(CONFIG_KEY))
  } catch {
    return null
  }
}

// Warm the Firebase chunks before the user taps the switch.
export function preloadPush() {
  import('@firebase/app').catch(() => {})
  import('@firebase/messaging').catch(() => {})
  pushConfig().catch(() => {})
}

const isIos = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
const isStandalone = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true

function localState(config) {
  if (!window.isSecureContext) return 'insecure'
  if (isIos() && !isStandalone()) return 'ios-install'
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) return 'unsupported'
  if (!config) return null
  if (!config.enabled) return 'off-server'
  if (Notification.permission === 'denied') return 'denied'
  return Notification.permission === 'granted' && storedToken() ? 'on' : 'ready'
}

// Answer from the cached config right away; null means "ask the server".
export function pushStateNow() {
  return localState(cachedConfig())
}

// One of: ready, on, denied, insecure, ios-install, unsupported, off-server.
export async function pushState() {
  const early = localState({ enabled: true })
  if (['insecure', 'ios-install', 'unsupported'].includes(early)) return early
  const config = await pushConfig()
  if (!config.enabled) return 'off-server'
  if (Notification.permission === 'denied') return 'denied'
  return Notification.permission === 'granted' && storedToken() ? 'on' : 'ready'
}

async function messaging(config) {
  const [{ initializeApp, getApps }, { getMessaging }] = await Promise.all([import('@firebase/app'), import('@firebase/messaging')])
  const app = getApps()[0] ?? initializeApp(config.firebase)
  return getMessaging(app)
}

export async function enablePush() {
  const config = await pushConfig()
  if (!config.enabled) throw new Error('push disabled')
  if ((await Notification.requestPermission()) !== 'granted') return false
  const registration = await navigator.serviceWorker.ready
  const { getToken } = await import('@firebase/messaging')
  const token = await getToken(await messaging(config), { vapidKey: config.vapidKey, serviceWorkerRegistration: registration })
  await api('/notifications/devices/', { method: 'POST', body: { token } })
  storeToken(token)
  return true
}

export async function disablePush() {
  const token = storedToken()
  storeToken(null)
  if (!token) return
  await api('/notifications/devices/', { method: 'DELETE', body: { token } }).catch(() => {})
  try {
    const config = await pushConfig()
    if (config.enabled) {
      const { deleteToken } = await import('@firebase/messaging')
      await deleteToken(await messaging(config))
    }
  } catch {
    /* best effort */
  }
}
