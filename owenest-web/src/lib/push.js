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

const isIos = () => /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)
const isStandalone = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true

// One of: ready, on, denied, insecure, ios-install, unsupported, off-server.
export async function pushState() {
  if (!window.isSecureContext) return 'insecure'
  if (isIos() && !isStandalone()) return 'ios-install'
  if (!('serviceWorker' in navigator) || !('PushManager' in window) || !('Notification' in window)) return 'unsupported'
  const config = await api('/notifications/push-config/')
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
  const config = await api('/notifications/push-config/')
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
    const config = await api('/notifications/push-config/')
    if (config.enabled) {
      const { deleteToken } = await import('@firebase/messaging')
      await deleteToken(await messaging(config))
    }
  } catch {
    /* best effort */
  }
}
