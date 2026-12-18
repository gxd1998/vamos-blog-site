import { computed, ref } from 'vue'
import { api, type CustomTheme } from '@/api'
import { syncStatusBar } from '@/utils/nativeBridge'

export type SeasonFx = 'none' | 'snow' | 'rain' | 'leaf' | 'glow'

export interface ScrollTheme {
  key: string
  name: string
  seasonTag: string
  description: string
  mode: 'light' | 'dark'
  bg: string
  bgDeep: string
  card: string
  cardSolid: string
  nav: string
  ink: string
  inkSec: string
  inkMuted: string
  inkFaint: string
  line: string
  lineStrong: string
  accent: string
  accentHover: string
  accentSoft: string
  sub: string
  subSoft: string
  dotA: string
  dotB: string
  fx: SeasonFx
  wallpaperUrl: string
  wallpaperOpacity: number
  playlistId: number | null
  playlistName: string | null
  customId?: number
}

export const BUILTIN_THEMES: ScrollTheme[] = [
  {
    key: 'spring',
    name: '春 · 烟雨竹影',
    seasonTag: '春烟',
    description: '淡青宣纸配斜风细雨与远山翠竹，清润透气',
    mode: 'light',
    bg: '#f2f5f0',
    bgDeep: '#e6ede3',
    card: 'rgba(252, 254, 250, 0.78)',
    cardSolid: '#f8fbf6',
    nav: 'rgba(242, 245, 240, 0.85)',
    ink: '#1a231e',
    inkSec: '#3e4f46',
    inkMuted: '#6f8076',
    inkFaint: '#99a89f',
    line: 'rgba(30, 56, 44, 0.12)',
    lineStrong: 'rgba(30, 56, 44, 0.26)',
    accent: '#c04851',
    accentHover: '#a23841',
    accentSoft: 'rgba(192, 72, 81, 0.10)',
    sub: '#2e6b57',
    subSoft: 'rgba(46, 107, 87, 0.11)',
    dotA: 'rgba(46, 107, 87, 0.055)',
    dotB: 'rgba(46, 107, 87, 0.03)',
    fx: 'rain',
    wallpaperUrl: '',
    wallpaperOpacity: 0,
    playlistId: null,
    playlistName: null,
  },
  {
    key: 'summer',
    name: '夏 · 荷风清漪',
    seasonTag: '夏荷',
    description: '素玉青白底色配碧荷涟漪与微萤点缀，暑气顿消',
    mode: 'light',
    bg: '#f0f5f5',
    bgDeep: '#e3eded',
    card: 'rgba(250, 254, 254, 0.78)',
    cardSolid: '#f7fbfb',
    nav: 'rgba(240, 245, 245, 0.85)',
    ink: '#162426',
    inkSec: '#384f52',
    inkMuted: '#698083',
    inkFaint: '#93a6a9',
    line: 'rgba(22, 54, 58, 0.12)',
    lineStrong: 'rgba(22, 54, 58, 0.26)',
    accent: '#c74c54',
    accentHover: '#a93b43',
    accentSoft: 'rgba(199, 76, 84, 0.10)',
    sub: '#256c75',
    subSoft: 'rgba(37, 108, 117, 0.11)',
    dotA: 'rgba(37, 108, 117, 0.05)',
    dotB: 'rgba(37, 108, 117, 0.028)',
    fx: 'glow',
    wallpaperUrl: '',
    wallpaperOpacity: 0,
    playlistId: null,
    playlistName: null,
  },
  {
    key: 'autumn',
    name: '秋 · 霜林飞鸿',
    seasonTag: '秋鸿',
    description: '经典古宣暖白配丹枫朱砂与苍茫远岫，最耐长读',
    mode: 'light',
    bg: '#f6f2e9',
    bgDeep: '#ede7d9',
    card: 'rgba(255, 253, 248, 0.78)',
    cardSolid: '#fcfaf4',
    nav: 'rgba(246, 242, 233, 0.84)',
    ink: '#1c1a17',
    inkSec: '#4a453d',
    inkMuted: '#7f786c',
    inkFaint: '#a79f91',
    line: 'rgba(38, 33, 26, 0.12)',
    lineStrong: 'rgba(38, 33, 26, 0.28)',
    accent: '#b53526',
    accentHover: '#96291c',
    accentSoft: 'rgba(181, 53, 38, 0.09)',
    sub: '#8c5a2b',
    subSoft: 'rgba(140, 90, 43, 0.11)',
    dotA: 'rgba(110, 88, 60, 0.055)',
    dotB: 'rgba(110, 88, 60, 0.032)',
    fx: 'leaf',
    wallpaperUrl: '',
    wallpaperOpacity: 0,
    playlistId: null,
    playlistName: null,
  },
  {
    key: 'winter',
    name: '冬 · 踏雪寻梅',
    seasonTag: '冬雪',
    description: '澄澈冷白宣纸配松烟寒山、寒梅红印与轻柔飘雪',
    mode: 'light',
    bg: '#f3f5f8',
    bgDeep: '#e7ecf2',
    card: 'rgba(252, 253, 255, 0.80)',
    cardSolid: '#fafbfd',
    nav: 'rgba(243, 245, 248, 0.86)',
    ink: '#1a2028',
    inkSec: '#3f4956',
    inkMuted: '#737f8e',
    inkFaint: '#9da7b4',
    line: 'rgba(26, 36, 48, 0.11)',
    lineStrong: 'rgba(26, 36, 48, 0.25)',
    accent: '#b62d38',
    accentHover: '#96212b',
    accentSoft: 'rgba(182, 45, 56, 0.10)',
    sub: '#455b70',
    subSoft: 'rgba(69, 91, 112, 0.11)',
    dotA: 'rgba(50, 66, 84, 0.048)',
    dotB: 'rgba(50, 66, 84, 0.025)',
    fx: 'snow',
    wallpaperUrl: '',
    wallpaperOpacity: 0,
    playlistId: null,
    playlistName: null,
  },
  {
    key: 'night',
    name: '夜 · 松烟徽墨',
    seasonTag: '夜墨',
    description: '深沉徽墨暗底配冷月青峦与暖朱砂，夜间静读护眼',
    mode: 'dark',
    bg: '#131210',
    bgDeep: '#1b1916',
    card: 'rgba(26, 24, 21, 0.78)',
    cardSolid: '#1c1a17',
    nav: 'rgba(19, 18, 16, 0.84)',
    ink: '#ece5d8',
    inkSec: '#c7beb0',
    inkMuted: '#8f8679',
    inkFaint: '#625b50',
    line: 'rgba(236, 229, 216, 0.11)',
    lineStrong: 'rgba(236, 229, 216, 0.25)',
    accent: '#d45240',
    accentHover: '#e36553',
    accentSoft: 'rgba(212, 82, 64, 0.14)',
    sub: '#6ca89b',
    subSoft: 'rgba(108, 168, 155, 0.13)',
    dotA: 'rgba(236, 226, 206, 0.04)',
    dotB: 'rgba(236, 226, 206, 0.02)',
    fx: 'glow',
    wallpaperUrl: '',
    wallpaperOpacity: 0,
    playlistId: null,
    playlistName: null,
  },
]

const KEY_STORAGE = 'vamos-scroll-theme-key'
const AUTO_STORAGE = 'vamos-scroll-auto-season'
const FX_STORAGE = 'vamos-scroll-fx-enabled'
const LAST_LIGHT_STORAGE = 'vamos-scroll-last-light'

export const activeThemeKey = ref<string>('autumn')
export const autoSeason = ref<boolean>(false)
export const fxEnabled = ref<boolean>(true)
export const customThemes = ref<ScrollTheme[]>([])
export const isDark = ref<boolean>(false)
export const linkedPlaylistBanner = ref<{
  themeName: string
  playlistId: number
  playlistName: string
} | null>(null)

export function getSeasonKeyByDate(date = new Date()): string {
  const m = date.getMonth() + 1
  if (m >= 3 && m <= 5) return 'spring'
  if (m >= 6 && m <= 8) return 'summer'
  if (m >= 9 && m <= 11) return 'autumn'
  return 'winter'
}

function hexToRgba(hex: string, alpha: number): string {
  const clean = hex.replace('#', '').trim()
  if (!/^[0-9a-fA-F]{6}$/.test(clean)) return `rgba(181, 53, 38, ${alpha})`
  const r = parseInt(clean.slice(0, 2), 16)
  const g = parseInt(clean.slice(2, 4), 16)
  const b = parseInt(clean.slice(4, 6), 16)
  return `rgba(${r}, ${g}, ${b}, ${alpha})`
}

function customToScrollTheme(ct: CustomTheme): ScrollTheme {
  const dark = ct.mode === 'dark'
  const bg = ct.bg_color || (dark ? '#131210' : '#f6f2e9')
  const accent = ct.accent_color || (dark ? '#c9a259' : '#b53526')
  const sub = ct.sub_color || (dark ? '#6ca89b' : '#3a6860')
  return {
    key: `custom:${ct.id}`,
    customId: ct.id,
    name: ct.name,
    seasonTag: '自创',
    description: ct.description || '个人定制画卷',
    mode: ct.mode,
    bg,
    bgDeep: dark ? '#1c1a17' : '#eae4d7',
    card: dark ? 'rgba(24, 22, 19, 0.76)' : 'rgba(255, 253, 248, 0.78)',
    cardSolid: dark ? '#1a1815' : '#fcfaf4',
    nav: hexToRgba(bg, 0.85),
    ink: dark ? '#efe7d8' : '#1c1a17',
    inkSec: dark ? '#cabfa9' : '#4a453d',
    inkMuted: dark ? '#928776' : '#7f786c',
    inkFaint: dark ? '#655d50' : '#a79f91',
    line: dark ? hexToRgba(accent, 0.18) : 'rgba(38, 33, 26, 0.12)',
    lineStrong: dark ? hexToRgba(accent, 0.34) : 'rgba(38, 33, 26, 0.28)',
    accent,
    accentHover: accent,
    accentSoft: hexToRgba(accent, dark ? 0.15 : 0.10),
    sub,
    subSoft: hexToRgba(sub, dark ? 0.15 : 0.11),
    dotA: dark ? 'rgba(236, 226, 206, 0.04)' : 'rgba(110, 88, 60, 0.05)',
    dotB: dark ? 'rgba(236, 226, 206, 0.02)' : 'rgba(110, 88, 60, 0.028)',
    fx: ct.fx_type || 'none',
    wallpaperUrl: ct.wallpaper_url || '',
    wallpaperOpacity: ct.wallpaper_opacity ?? 0.22,
    playlistId: ct.playlist_id,
    playlistName: ct.playlist_name || null,
  }
}

export const allThemes = computed<ScrollTheme[]>(() => [
  ...BUILTIN_THEMES,
  ...customThemes.value,
])

export const activeTheme = computed<ScrollTheme>(() => {
  return (
    allThemes.value.find((t) => t.key === activeThemeKey.value) ||
    BUILTIN_THEMES.find((t) => t.key === 'autumn')!
  )
})

function applyScrollTheme(t: ScrollTheme) {
  const root = document.documentElement
  isDark.value = t.mode === 'dark'
  root.classList.toggle('dark', isDark.value)

  const vars: Record<string, string> = {
    '--bg-paper': t.bg,
    '--bg-paper-deep': t.bgDeep,
    '--bg-card': t.card,
    '--bg-card-solid': t.cardSolid,
    '--bg-nav': t.nav,
    '--ink-primary': t.ink,
    '--ink-secondary': t.inkSec,
    '--ink-muted': t.inkMuted,
    '--ink-faint': t.inkFaint,
    '--line-hair': t.line,
    '--line-strong': t.lineStrong,
    '--seal-red': t.accent,
    '--seal-red-hover': t.accentHover,
    '--seal-red-soft': t.accentSoft,
    '--celadon': t.sub,
    '--celadon-soft': t.subSoft,
    '--paper-dot-a': t.dotA,
    '--paper-dot-b': t.dotB,
  }
  for (const [k, v] of Object.entries(vars)) {
    root.style.setProperty(k, v)
  }

  // 同步手机 PWA 与安卓原生状态栏颜色
  const metaTheme = document.querySelector('meta[name="theme-color"]')
  if (metaTheme) {
    metaTheme.setAttribute('content', t.bg)
  }
  syncStatusBar(t.bg, t.mode === 'dark')
}

export function selectTheme(key: string, fromUser = true) {
  if (fromUser) {
    autoSeason.value = false
    localStorage.setItem(AUTO_STORAGE, '0')
  }
  activeThemeKey.value = key
  localStorage.setItem(KEY_STORAGE, key)
  const found = activeTheme.value
  if (found.mode === 'light') {
    localStorage.setItem(LAST_LIGHT_STORAGE, found.key)
  }
  applyScrollTheme(found)

  if (fromUser && found.playlistId) {
    linkedPlaylistBanner.value = {
      themeName: found.name,
      playlistId: found.playlistId,
      playlistName: found.playlistName || '关联歌单',
    }
  } else if (fromUser) {
    linkedPlaylistBanner.value = null
  }
}

export function setAutoSeason(enabled: boolean) {
  autoSeason.value = enabled
  localStorage.setItem(AUTO_STORAGE, enabled ? '1' : '0')
  if (enabled) {
    selectTheme(getSeasonKeyByDate(), false)
  }
}

export function toggleFx() {
  fxEnabled.value = !fxEnabled.value
  localStorage.setItem(FX_STORAGE, fxEnabled.value ? '1' : '0')
}

export function toggleTheme() {
  if (isDark.value) {
    const lastLight = localStorage.getItem(LAST_LIGHT_STORAGE) || getSeasonKeyByDate()
    selectTheme(lastLight, true)
  } else {
    selectTheme('night', true)
  }
}

export async function loadCustomThemes() {
  try {
    const list = await api.themes()
    customThemes.value = list.map(customToScrollTheme)
    // 若用户之前选了自定义画卷，加载完成后重新应用
    if (activeThemeKey.value.startsWith('custom:')) {
      applyScrollTheme(activeTheme.value)
    }
  } catch {
    // 静默忽略
  }
}

export function initTheme() {
  fxEnabled.value = localStorage.getItem(FX_STORAGE) !== '0'
  autoSeason.value = localStorage.getItem(AUTO_STORAGE) === '1'

  const legacy = localStorage.getItem('vamos-ink-theme')
  const savedKey = localStorage.getItem(KEY_STORAGE)

  if (autoSeason.value) {
    activeThemeKey.value = getSeasonKeyByDate()
  } else if (savedKey) {
    activeThemeKey.value = savedKey
  } else if (legacy === 'dark') {
    activeThemeKey.value = 'night'
  } else {
    // 首次访问顺应当前真实季节，眼前一亮
    activeThemeKey.value = getSeasonKeyByDate()
  }

  applyScrollTheme(activeTheme.value)
  loadCustomThemes()
}
