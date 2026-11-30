import { ref } from 'vue'

const query = window.matchMedia('(min-width: 1024px)')
const isDesktop = ref(query.matches)
query.addEventListener('change', (e) => (isDesktop.value = e.matches))

export function useBreakpoint() {
  return { isDesktop }
}
