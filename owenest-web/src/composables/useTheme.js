import { ref, watch } from 'vue'

const KEY = 'owenest-theme'
const read = () => {
  try {
    return localStorage.getItem(KEY) || 'system'
  } catch {
    return 'system'
  }
}

export const theme = ref(read())

function apply(value) {
  const root = document.documentElement
  if (value === 'system') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', value)
  const dark = value === 'dark' || (value === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#0b0e14' : '#f5f6f8')
}

watch(
  theme,
  (value) => {
    apply(value)
    try {
      localStorage.setItem(KEY, value)
    } catch {
      /* private mode */
    }
  },
  { immediate: true },
)
