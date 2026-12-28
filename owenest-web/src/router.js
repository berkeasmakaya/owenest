import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from './stores/auth'

const routes = [
  { path: '/login', component: () => import('./views/LoginView.vue'), meta: { guest: true, title: 'Giriş yap' } },
  { path: '/register', component: () => import('./views/RegisterView.vue'), meta: { guest: true, title: 'Kayıt ol' } },
  { path: '/', redirect: (to) => ({ path: to.query.yeni ? '/gruplar' : '/ledger', query: to.query }) },
  { path: '/gruplar', component: () => import('./views/NestsView.vue'), meta: { title: 'Gruplar' } },
  { path: '/nests/:id(\\d+)', component: () => import('./views/NestDetailView.vue'), props: true },
  { path: '/join/:code', component: () => import('./views/JoinView.vue'), props: true, meta: { title: 'Gruba katıl' } },
  { path: '/ledger', component: () => import('./views/LedgerView.vue'), meta: { title: 'Cüzdan' } },
  { path: '/ledger/kart/:id(\\d+)', component: () => import('./views/CardView.vue'), props: true, meta: { title: 'Kart' } },
  { path: '/ledger/genel', component: () => import('./views/WalletOverviewView.vue'), meta: { title: 'Genel durum' } },
  { path: '/birikim', component: () => import('./views/SavingsView.vue'), meta: { title: 'Birikim' } },
  { path: '/notifications', component: () => import('./views/NotificationsView.vue'), meta: { title: 'Bildirimler' } },
  { path: '/profile', component: () => import('./views/ProfileView.vue'), meta: { title: 'Profil' } },
  { path: '/:rest(.*)*', component: () => import('./views/NotFoundView.vue'), meta: { title: 'Bulunamadı' } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: (to, from, saved) => saved ?? { top: 0 },
})

router.beforeEach(async (to) => {
  const auth = useAuth()
  if (!auth.loaded) await auth.load()
  if (!to.meta.guest && !auth.user) return { path: '/login', query: to.fullPath !== '/' ? { next: to.fullPath } : {} }
  if (to.meta.guest && auth.user) return '/'
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · OweNest` : 'OweNest'
})

export default router
