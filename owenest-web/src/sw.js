import { clientsClaim } from 'workbox-core'
import { cleanupOutdatedCaches, createHandlerBoundToURL, precacheAndRoute } from 'workbox-precaching'
import { NavigationRoute, registerRoute } from 'workbox-routing'

self.skipWaiting()
clientsClaim()
precacheAndRoute(self.__WB_MANIFEST)
cleanupOutdatedCaches()
registerRoute(
  new NavigationRoute(createHandlerBoundToURL('index.html'), {
    denylist: [/^\/api/, /^\/admin/, /^\/static/],
  }),
)

// FCM data messages arrive as { data: { title, body, url, tag } }.
self.addEventListener('push', (event) => {
  let data = {}
  try {
    data = event.data?.json()?.data ?? {}
  } catch {
    /* malformed payload */
  }
  const url = typeof data.url === 'string' && data.url.startsWith('/') ? data.url : '/notifications'
  // Open windows refresh their data.
  self.clients.matchAll({ type: 'window' }).then((all) => all.forEach((c) => c.postMessage({ type: 'push' })))
  event.waitUntil(
    self.registration.showNotification(data.title || 'OweNest', {
      body: data.body || 'Yeni bir gelişme var',
      icon: '/icon-192.png',
      badge: '/icon-192.png',
      tag: data.tag,
      lang: 'tr',
      data: { url },
    }),
  )
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = event.notification.data?.url ?? '/'
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then((clients) => {
      const client = clients.find((c) => new URL(c.url).origin === self.location.origin)
      if (client) return client.focus().then((c) => c.navigate(url))
      return self.clients.openWindow(url)
    }),
  )
})
