<template>
  <div class="min-h-[85vh] py-6 px-3 sm:px-6 transition-colors duration-300" :style="readerThemeStyle">
    <div class="mx-auto transition-all duration-200" :style="{ maxWidth: `${prefs.maxWidth}px` }">
      <!-- 顶部极简阅读工具条 -->
      <div
        class="flex flex-wrap items-center justify-between gap-2 pb-4 mb-6 border-b text-xs"
        style="border-color: var(--line-hair);"
      >
        <div class="flex items-center gap-2 min-w-0">
          <router-link :to="`/novel/book/${bookId}`" class="hover:text-[var(--seal-red)] font-serif-cn shrink-0">
            ← {{ chapter?.book_title || '返回目录' }}
          </router-link>
          <span v-if="chapter" class="opacity-40">/</span>
          <span v-if="chapter" class="font-mono-num opacity-70 shrink-0">
            {{ chapter.chapter_index }} / {{ chapter.total_chapters }}
          </span>
        </div>

        <div class="flex items-center gap-1.5">
          <button
            type="button"
            @click="openCatalog"
            class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer"
            style="border-color: var(--line-strong);"
          >
            目录
          </button>
          <button
            type="button"
            @click="settingsOpen = !settingsOpen"
            class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer"
            style="border-color: var(--line-strong);"
          >
            排版
          </button>
        </div>
      </div>

      <!-- 排版设置浮层 -->
      <div
        v-if="settingsOpen"
        class="mb-6 p-4 rounded-sm border space-y-3 text-xs"
        style="background: var(--bg-card); border-color: var(--line-strong);"
      >
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">纸色：</span>
          <div class="flex gap-1.5">
            <button
              v-for="p in paperOptions"
              :key="p.id"
              type="button"
              @click="setPref('paper', p.id)"
              class="px-3 py-1 rounded-sm border font-serif-cn cursor-pointer"
              :style="prefs.paper === p.id ? 'border-color: var(--seal-red); color: var(--seal-red);' : 'border-color: var(--line-hair);'"
            >
              {{ p.label }}
            </button>
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">字号：{{ prefs.fontSize }}px</span>
          <div class="flex items-center gap-2">
            <button type="button" @click="setPref('fontSize', Math.max(15, prefs.fontSize - 1))" class="px-2.5 py-0.5 rounded border cursor-pointer" style="border-color: var(--line-hair);">A-</button>
            <button type="button" @click="setPref('fontSize', Math.min(26, prefs.fontSize + 1))" class="px-2.5 py-0.5 rounded border cursor-pointer" style="border-color: var(--line-hair);">A+</button>
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">版宽：</span>
          <div class="flex gap-1.5">
            <button
              v-for="w in [680, 780, 920]"
              :key="w"
              type="button"
              @click="setPref('maxWidth', w)"
              class="px-2.5 py-0.5 rounded border font-mono-num cursor-pointer"
              :style="prefs.maxWidth === w ? 'border-color: var(--seal-red); color: var(--seal-red);' : 'border-color: var(--line-hair);'"
            >
              {{ w }}px
            </button>
          </div>
        </div>
      </div>

      <!-- 正文 -->
      <div v-if="loading" class="space-y-4 py-12">
        <div class="h-8 w-1/2 rounded animate-pulse" style="background: var(--code-bg);" />
        <div class="h-96 rounded animate-pulse" style="background: var(--code-bg);" />
      </div>

      <article v-else-if="chapter" class="space-y-7 ink-enter">
        <header class="space-y-2 pb-4 border-b" style="border-color: var(--line-hair);">
          <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold leading-snug">
            {{ chapter.title }}
          </h1>
          <div class="text-xs font-mono-num opacity-65">
            本回 {{ chapter.word_count }} 字 · 键盘 ← / → 快速翻章
          </div>
        </header>

        <div
          class="font-serif-cn space-y-5 tracking-wide"
          :style="{ fontSize: `${prefs.fontSize}px`, lineHeight: 1.95 }"
        >
          <p v-for="(para, idx) in paragraphs" :key="idx" class="indent-[2em]">
            {{ para }}
          </p>
        </div>

        <!-- 底部翻章栏 -->
        <nav
          class="pt-8 mt-10 border-t grid grid-cols-3 gap-3 text-center text-sm font-serif-cn"
          style="border-color: var(--line-hair);"
        >
          <button
            type="button"
            :disabled="!chapter.has_prev"
            @click="goChapter(chapter.chapter_index - 1)"
            class="py-3 rounded-sm border cursor-pointer disabled:opacity-30 hover:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
          >
            ← 上一章
          </button>
          <button
            type="button"
            @click="openCatalog"
            class="py-3 rounded-sm border cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
          >
            目录 ({{ chapter.chapter_index }}/{{ chapter.total_chapters }})
          </button>
          <button
            type="button"
            :disabled="!chapter.has_next"
            @click="goChapter(chapter.chapter_index + 1)"
            class="py-3 rounded-sm ink-seal cursor-pointer disabled:opacity-30"
          >
            下一章 →
          </button>
        </nav>
      </article>
    </div>

    <!-- 侧滑目录抽屉 -->
    <Teleport to="body">
      <div
        v-if="catalogOpen"
        class="fixed inset-0 z-50 flex justify-end"
        style="background: rgba(12, 11, 9, 0.55); backdrop-filter: blur(4px);"
        @click.self="catalogOpen = false"
      >
        <div
          class="w-full max-w-sm h-full flex flex-col border-l shadow-2xl"
          style="background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);"
        >
          <div class="p-4 border-b flex items-center justify-between gap-2" style="border-color: var(--line-hair);">
            <span class="font-serif-cn font-bold text-sm">章节目录 ({{ allChapters.length }})</span>
            <button type="button" @click="catalogOpen = false" class="text-xs px-2 py-1 cursor-pointer">关闭</button>
          </div>
          <div class="p-3 border-b" style="border-color: var(--line-hair);">
            <input
              v-model="catQuery"
              type="text"
              placeholder="快速定位章节…"
              class="w-full px-3 py-1.5 text-xs rounded-sm border bg-transparent outline-none"
              style="border-color: var(--line-hair);"
            />
          </div>
          <div class="flex-1 overflow-y-auto p-2 space-y-0.5 text-xs">
            <button
              v-for="c in filteredCatalog"
              :key="c.chapter_index"
              type="button"
              @click="goChapter(c.chapter_index); catalogOpen = false"
              class="w-full text-left px-3 py-2 rounded-sm truncate cursor-pointer block transition hover:bg-[var(--seal-red-soft)]"
              :style="
                chapter?.chapter_index === c.chapter_index
                  ? 'color: var(--seal-red); font-weight: 600; background: var(--seal-red-soft);'
                  : 'color: var(--ink-secondary);'
              "
            >
              {{ c.title }}
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, type NovelChapterDetail, type NovelChapterMeta } from '@/api'

const route = useRoute()
const router = useRouter()
const bookId = computed(() => String(route.params.bookId || ''))

const loading = ref(true)
const chapter = ref<NovelChapterDetail | null>(null)
const settingsOpen = ref(false)
const catalogOpen = ref(false)
const allChapters = ref<NovelChapterMeta[]>([])
const catQuery = ref('')

const paperOptions = [
  { id: 'auto', label: '跟随全站' },
  { id: 'xuan', label: '宣纸暖白' },
  { id: 'jade', label: '豆沙护眼' },
  { id: 'ink', label: '徽墨夜读' },
]

const savedPrefs = JSON.parse(localStorage.getItem('vamos-novel-prefs') || '{}')
const prefs = reactive({
  paper: savedPrefs.paper || 'auto',
  fontSize: savedPrefs.fontSize || 19,
  maxWidth: savedPrefs.maxWidth || 780,
})

function setPref(key: 'paper' | 'fontSize' | 'maxWidth', val: any) {
  ;(prefs as any)[key] = val
  localStorage.setItem('vamos-novel-prefs', JSON.stringify(prefs))
}

const readerThemeStyle = computed(() => {
  if (prefs.paper === 'xuan') return { backgroundColor: '#f6f2e9', color: '#1c1a17' }
  if (prefs.paper === 'jade') return { backgroundColor: '#e6efe6', color: '#1f2b22' }
  if (prefs.paper === 'ink') return { backgroundColor: '#131210', color: '#d8d0c2' }
  return {}
})

const paragraphs = computed(() => {
  if (!chapter.value?.content) return []
  return chapter.value.content
    .split(/\n+/)
    .map((s) => s.trim())
    .filter(Boolean)
})

const filteredCatalog = computed(() => {
  const q = catQuery.value.trim().toLowerCase()
  if (!q) return allChapters.value
  return allChapters.value.filter((c) => c.title.toLowerCase().includes(q))
})

async function loadChapter(idx: number) {
  loading.value = true
  try {
    chapter.value = await api.novelChapterContent(bookId.value, idx)
    document.title = `${chapter.value.title} · ${chapter.value.book_title}`
    window.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior })
    api.novelSaveProgress(bookId.value, idx, 0).catch(() => {})
  } finally {
    loading.value = false
  }
}

function goChapter(idx: number) {
  router.push(`/novel/read/${bookId.value}/${idx}`)
}

async function openCatalog() {
  catalogOpen.value = true
  if (allChapters.value.length === 0) {
    allChapters.value = await api.novelChapters(bookId.value)
  }
}

function onKeydown(e: KeyboardEvent) {
  if (!chapter.value || catalogOpen.value) return
  if (e.key === 'ArrowLeft' && chapter.value.has_prev) {
    goChapter(chapter.value.chapter_index - 1)
  } else if (e.key === 'ArrowRight' && chapter.value.has_next) {
    goChapter(chapter.value.chapter_index + 1)
  }
}

watch(
  () => [route.params.bookId, route.params.chapter],
  async ([bid, ch]) => {
    if (!bid) return
    if (ch) {
      await loadChapter(Number(ch))
    } else {
      const prog = await api.novelGetProgress(String(bid)).catch(() => null)
      await loadChapter(prog?.chapter_index || 1)
    }
  },
  { immediate: true }
)

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>
