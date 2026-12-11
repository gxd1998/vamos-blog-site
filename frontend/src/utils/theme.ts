import { ref } from 'vue'

const STORAGE_KEY = 'vamos-ink-theme'
export const isDark = ref(false)

export function initTheme() {
  const saved = localStorage.getItem(STORAGE_KEY)
  if (saved === 'dark') {
    isDark.value = true
  } else if (saved === 'light') {
    isDark.value = false
  } else {
    isDark.value = false // 默认宣纸昼境，凸显新中式纸墨画意境
  }
  applyTheme()
}

export function toggleTheme() {
  isDark.value = !isDark.value
  localStorage.setItem(STORAGE_KEY, isDark.value ? 'dark' : 'light')
  applyTheme()
}

function applyTheme() {
  document.documentElement.classList.toggle('dark', isDark.value)
}
