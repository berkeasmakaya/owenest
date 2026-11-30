import { createRouter, createWebHistory } from 'vue-router'
import { useAuth } from './stores/auth'

const routes = [
  { path: '/login', component: () => import('./views/LoginView.vue'), meta: { guest: true } },
  { path: '/register', component: () => import('./views/RegisterView.vue'), meta: { guest: true } },
  { path: '/', component: () => import('./views/NestsView.vue') },
  { path: '/nests/:id', component: () => import('./views/NestDetailView.vue'), props: true },
  { path: '/ledger', component: () => import('./views/LedgerView.vue') },
  { path: '/profile', component: () => import('./views/ProfileView.vue') },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async (to) => {
  const auth = useAuth()
  if (!auth.loaded) await auth.load()
  if (!to.meta.guest && !auth.user) return '/login'
  if (to.meta.guest && auth.user) return '/'
})

export default router
