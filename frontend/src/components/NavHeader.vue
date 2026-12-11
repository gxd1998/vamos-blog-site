<template>
  <header
    class="sticky top-0 z-30 border-b transition-colors duration-300"
    style="background: var(--bg-nav); border-color: var(--line-hair); backdrop-filter: blur(14px);"
  >
    <div class="max-w-6xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-3">
      <!-- 左侧：朱砂方印 + 站名 -->
      <div class="flex items-center gap-3 min-w-0">
        <router-link to="/" class="flex items-center gap-2.5 group shrink-0">
          <span
            class="ink-seal w-8 h-8 rounded-[4px] flex items-center justify-center font-serif-cn font-bold text-xs transition-transform duration-200 group-hover:scale-105"
          >
            方隅
          </span>
          <div class="leading-tight">
            <div class="font-serif-cn text-base sm:text-lg font-bold tracking-[0.22em] text-[var(--ink-primary)]">
              一方隅
            </div>
            <div class="hidden sm:block text-[11px] tracking-widest uppercase text-[var(--ink-muted)] font-mono-num">
              Vamos · Ink & Notes
            </div>
          </div>
        </router-link>

        <!-- 紧凑天气徽章 -->
        <router-link
          to="/weather"
          v-if="weatherBrief"
          class="hidden lg:inline-flex items-center gap-1.5 ml-2 px-2.5 py-1 rounded-full text-xs border transition hover:border-[var(--line-strong)]"
          style="border-color: var(--line-hair); color: var(--ink-secondary);"
          title="查看完整天象天气"
        >
          <CloudSun class="w-3.5 h-3.5 text-[var(--celadon)]" />
          <span>{{ weatherBrief.city }}</span>
          <span class="font-mono-num font-medium text-[var(--ink-primary)]">{{ weatherBrief.temp }}°</span>
          <span class="text-[var(--ink-muted)]">{{ weatherBrief.text }}</span>
        </router-link>
      </div>

      <!-- 中部：雅致导航 -->
      <nav class="hidden md:flex items-center gap-6 text-sm font-serif-cn tracking-widest">
        <router-link
          v-for="item in navItems"
          :key="item.to"
          :to="item.to"
          class="relative py-1 transition-colors"
          :class="isActive(item.to) ? 'text-[var(--seal-red)] font-semibold' : 'text-[var(--ink-muted)] hover:text-[var(--ink-primary)]'"
        >
          {{ item.label }}
          <span
            v-if="isActive(item.to)"
            class="absolute left-0 right-0 -bottom-[21px] h-[2px] bg-[var(--seal-red)]"
          />
        </router-link>
      </nav>

      <!-- 右侧操作区 -->
      <div class="flex items-center gap-1.5 sm:gap-2">
        <!-- 实时时钟（桌面端） -->
        <router-link
          to="/calendar"
          class="hidden xl:flex items-center gap-1.5 px-2.5 py-1 text-xs font-mono-num text-[var(--ink-muted)] hover:text-[var(--ink-primary)] transition"
          :title="`${lunarToday.yearCN} ${lunarToday.full}`"
        >
          <span class="font-serif-cn">{{ lunarToday.full }}</span>
          <span class="opacity-40">·</span>
          <span>{{ clock }}</span>
        </router-link>

        <!-- ⌘K 搜索按钮 -->
        <button
          type="button"
          @click="$emit('openCmdk')"
          class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md text-xs border transition cursor-pointer hover:border-[var(--line-strong)]"
          style="border-color: var(--line-hair); color: var(--ink-muted);"
          title="全局搜索与快捷跳转 (Ctrl+K)"
        >
          <Search class="w-3.5 h-3.5" />
          <span class="hidden sm:inline">寻文</span>
          <kbd class="hidden sm:inline font-mono-num text-[11px] opacity-70">⌘K</kbd>
        </button>

        <!-- 四时画卷抽屉入口 -->
        <button
          type="button"
          @click="$emit('openTheme')"
          class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-md border text-xs font-serif-cn transition cursor-pointer hover:border-[var(--seal-red)] text-[var(--ink-secondary)]"
          style="border-color: var(--line-hair);"
          title="展开四时画卷 · 切换主题"
        >
          <Palette class="w-3.5 h-3.5 text-[var(--seal-red)]" />
          <span class="hidden sm:inline">画卷</span>
        </button>

        <!-- 昼 / 夜一键速切 -->
        <button
          type="button"
          @click="toggleTheme()"
          class="p-2 rounded-md border transition cursor-pointer hover:border-[var(--line-strong)] text-[var(--ink-secondary)]"
          style="border-color: var(--line-hair);"
          :title="isDark ? '切回昼境画卷' : '切至徽墨夜境'"
        >
          <Sun v-if="isDark" class="w-4 h-4" />
          <Moon v-else class="w-4 h-4" />
        </button>

        <!-- 器物架（登录可见） -->
        <router-link
          v-if="isAdmin"
          to="/homelab"
          class="p-2 rounded-md border transition hover:border-[var(--celadon)] text-[var(--ink-secondary)]"
          style="border-color: var(--line-hair);"
          title="器物架 · 私人 Homelab 导航与探针"
        >
          <Server class="w-4 h-4 text-[var(--celadon)]" />
        </router-link>

        <!-- 笔墨台（个人管理入口） -->
        <router-link
          to="/admin"
          class="relative p-2 rounded-md border transition hover:border-[var(--line-strong)] text-[var(--ink-secondary)]"
          style="border-color: var(--line-hair);"
          title="笔墨台 · 管理与导入"
        >
          <Feather class="w-4 h-4" />
          <span
            v-if="isAdmin"
            class="absolute top-1 right-1 w-1.5 h-1.5 rounded-full bg-[var(--seal-red)]"
          />
        </router-link>

        <!-- 移动端菜单按钮 -->
        <button
          type="button"
          @click="mobileOpen = !mobileOpen"
          class="md:hidden p-2 rounded-md border text-[var(--ink-secondary)] cursor-pointer"
          style="border-color: var(--line-hair);"
          aria-label="展开导航"
        >
          <X v-if="mobileOpen" class="w-4 h-4" />
          <Menu v-else class="w-4 h-4" />
        </button>
      </div>
    </div>

    <!-- 移动端折叠菜单 -->
    <div
      v-if="mobileOpen"
      class="md:hidden border-t px-4 py-3 space-y-1"
      style="background: var(--bg-card-solid); border-color: var(--line-hair);"
    >
      <router-link
        v-for="item in navItems"
        :key="item.to"
        :to="item.to"
        @click="mobileOpen = false"
        class="block px-3 py-2 rounded-md font-serif-cn text-sm tracking-widest"
        :class="isActive(item.to) ? 'text-[var(--seal-red)] bg-[var(--seal-red-soft)] font-semibold' : 'text-[var(--ink-secondary)]'"
      >
        {{ item.label }}
      </router-link>
    </div>
  </header>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { CloudSun, Feather, Menu, Moon, Palette, Search, Server, Sun, X } from 'lucide-vue-next'
import { api } from '@/api'
import { getLunarDetail } from '@/utils/lunar'
import { isDark, toggleTheme } from '@/utils/theme'

defineEmits<{ (e: 'openCmdk'): void; (e: 'openTheme'): void }>()

const route = useRoute()
const mobileOpen = ref(false)
const clock = ref('')
const isAdmin = ref(false)
const weatherBrief = ref<{ city: string; temp: string; text: string } | null>(null)
const lunarToday = computed(() => getLunarDetail(new Date()))

const navItems = [
  { to: '/', label: '卷首' },
  { to: '/docs', label: '文稿' },
  { to: '/music', label: '听雨' },
  { to: '/novel', label: '藏书' },
  { to: '/chronicle', label: '阅历' },
  { to: '/weather', label: '天象' },
  { to: '/calendar', label: '时令' },
]

function isActive(path: string) {
  if (path === '/') return route.path === '/'
  return route.path.startsWith(path)
}

function tickClock() {
  const now = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  clock.value = `${p(now.getHours())}:${p(now.getMinutes())}`
}

let timer: number | undefined

onMounted(async () => {
  tickClock()
  timer = window.setInterval(tickClock, 10000)

  api.authMe().then((r) => {
    isAdmin.value = r.authenticated
  }).catch(() => {})

  // 加载轻量导航栏天气（优先读用户上次选的城市）
  try {
    const savedCity = localStorage.getItem('vamos-weather-city')
    const parsed = savedCity ? JSON.parse(savedCity) : { id: '101020100', name: '上海' }
    const res = await api.weatherNow(parsed.id || '101020100')
    if (res.data?.now) {
      weatherBrief.value = {
        city: parsed.name || '上海',
        temp: res.data.now.temp,
        text: res.data.now.text,
      }
    }
  } catch {
    // 未配置天气 key 时静默不显示
  }
})

onUnmounted(() => {
  if (timer) window.clearInterval(timer)
})
</script>
