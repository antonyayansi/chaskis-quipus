import { onMounted, ref, watch } from 'vue'

const STORAGE_KEY = 'firma-theme'
const isDark = ref(false)
let bound = false

function apply(dark) {
  const root = document.documentElement
  root.classList.toggle('dark', dark)
  root.style.colorScheme = dark ? 'dark' : 'light'
}

export function useTheme() {
  if (!bound) {
    bound = true
    onMounted(() => {
      const saved = localStorage.getItem(STORAGE_KEY)
      if (saved === 'dark' || saved === 'light') {
        isDark.value = saved === 'dark'
      } else {
        isDark.value = window.matchMedia('(prefers-color-scheme: dark)').matches
      }
      apply(isDark.value)
    })
    watch(isDark, (v) => {
      apply(v)
      localStorage.setItem(STORAGE_KEY, v ? 'dark' : 'light')
    })
  }

  function toggle() {
    isDark.value = !isDark.value
  }

  function setDark(v) {
    isDark.value = !!v
  }

  return { isDark, toggle, setDark }
}

/** Call once at app boot (before mount) so first paint respects preference. */
export function initTheme() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    const dark =
      saved === 'dark' ||
      (saved !== 'light' && window.matchMedia('(prefers-color-scheme: dark)').matches)
    apply(dark)
    isDark.value = dark
  } catch {
    /* ignore */
  }
}
