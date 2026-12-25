<template>
  <main class="max-w-5xl mx-auto px-4 sm:px-6 pt-8 pb-14 space-y-7 ink-enter">
    <div class="text-xs font-serif-cn text-[var(--ink-muted)]">
      <button type="button" @click="goBack" class="hover:text-[var(--seal-red)] cursor-pointer">
        ← {{ fromSearch ? '返回搜索结果' : '返回藏书阁' }}
      </button>
    </div>

    <div v-if="loading" class="h-48 rounded-sm animate-pulse" style="background: var(--code-bg);" />

    <template v-else-if="book">
      <!-- 书籍概要卡 -->
      <section class="paper-card rounded-sm p-6 sm:p-8 flex flex-col sm:flex-row gap-6">
        <div
          class="w-32 h-44 rounded-[3px] overflow-hidden shrink-0 border flex items-center justify-center mx-auto sm:mx-0"
          style="border-color: var(--line-hair); background: linear-gradient(155deg, #2d4347, #1c1a17);"
        >
          <img v-if="book.cover_url" :src="book.cover_url" :alt="book.title" class="w-full h-full object-cover" />
          <span v-else class="font-serif-cn text-sm text-[#ece5d8] px-3 text-center">{{ book.title }}</span>
        </div>

        <div class="flex-1 min-w-0 space-y-3">
          <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold text-[var(--ink-primary)]">
            {{ book.title }}
          </h1>
          <div class="flex flex-wrap items-center gap-3 text-xs text-[var(--ink-muted)]">
            <span>作者：{{ book.author || '佚名' }}</span>
            <span v-if="book.category">· {{ book.category }}</span>
            <span v-if="book.word_count" class="font-mono-num">· {{ (book.word_count / 10000).toFixed(1) }} 万字</span>
            <span class="font-mono-num">· 共 {{ chapters.length || book.chapters_count || 0 }} 章</span>
          </div>
          <p class="text-sm text-[var(--ink-secondary)] leading-relaxed whitespace-pre-line">
            {{ book.description || '暂无简介' }}
          </p>

          <div class="pt-2 flex flex-wrap items-center gap-2.5 text-xs">
            <router-link
              v-if="chapters.length > 0"
              :to="`/novel/read/${book.book_id}/${book.progress?.chapter_index || 1}`"
              class="px-5 py-2 rounded-sm font-serif-cn ink-seal"
            >
              {{ book.progress?.chapter_index ? `继续阅读（第 ${book.progress.chapter_index} 章）` : '开始展卷阅读' }}
            </router-link>
            <button
              v-if="!book.in_shelf"
              type="button"
              @click="downloadNow"
              class="px-5 py-2 rounded-sm font-serif-cn ink-seal cursor-pointer"
            >
              加入书架并下载
            </button>
            <button
              v-else-if="!book.book_id.startsWith('local_')"
              type="button"
              @click="checkUpdate"
              class="px-3.5 py-2 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--celadon)]"
              style="border-color: var(--line-strong);"
            >
              检查追更
            </button>
            <button
              v-if="isAdmin && book.in_shelf && book.file_path"
              type="button"
              @click="reparse"
              class="px-3 py-2 rounded-sm border font-serif-cn cursor-pointer"
              style="border-color: var(--line-hair); color: var(--ink-muted);"
            >
              重新切章
            </button>
            <button
              v-if="isAdmin && book.in_shelf"
              type="button"
              @click="removeBook"
              class="px-3 py-2 rounded-sm border font-serif-cn text-[var(--seal-red)] cursor-pointer"
              style="border-color: var(--line-hair);"
            >
              移除此书
            </button>
          </div>
          <div v-if="notice" class="text-xs font-serif-cn text-[var(--celadon)] pt-1">{{ notice }}</div>
        </div>
      </section>

      <!-- 章节目录 -->
      <section v-if="chapters.length > 0" class="paper-card rounded-sm p-6 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3 pb-3 border-b" style="border-color: var(--line-hair);">
          <div class="font-serif-cn font-bold text-base text-[var(--ink-primary)]">
            章 节 目 录（{{ chapters.length }} 章）
          </div>
          <div class="flex items-center gap-2 text-xs">
            <input
              v-model="chFilter"
              type="text"
              placeholder="搜索章节名…"
              class="px-2.5 py-1 rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)] w-40"
              style="border-color: var(--line-hair);"
            />
            <button
              type="button"
              @click="reversed = !reversed"
              class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer"
              style="border-color: var(--line-hair);"
            >
              {{ reversed ? '倒序 ↓' : '正序 ↑' }}
            </button>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-x-6 gap-y-1.5 text-xs">
          <router-link
            v-for="ch in displayChapters"
            :key="ch.chapter_index"
            :to="`/novel/read/${book.book_id}/${ch.chapter_index}`"
            class="py-2 px-2 rounded-sm border-b truncate transition hover:text-[var(--seal-red)] hover:bg-[var(--seal-red-soft)]"
            style="border-color: var(--line-hair);"
            :style="
              book.progress?.chapter_index === ch.chapter_index
                ? 'color: var(--seal-red); font-weight: 600;'
                : 'color: var(--ink-secondary);'
            "
          >
            {{ ch.title }}
          </router-link>
        </div>

        <div v-if="filteredChapters.length > visibleLimit" class="text-center pt-3">
          <button
            type="button"
            @click="visibleLimit += 180"
            class="px-4 py-1.5 rounded-sm border text-xs font-serif-cn cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
          >
            展开更多章节（剩余 {{ filteredChapters.length - visibleLimit }} 章）
          </button>
        </div>
      </section>
    </template>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, type NovelBook, type NovelChapterMeta } from '@/api'

const route = useRoute()
const router = useRouter()
const bookId = computed(() => String(route.params.bookId || ''))
const fromSearch = computed(() => route.query.from === 'search')

function goBack() {
  const backPath = String(window.history.state?.back || '')
  if (backPath === '/novel' || backPath.startsWith('/novel?')) {
    router.back()
  } else if (fromSearch.value) {
    router.replace({ path: '/novel', query: { tab: 'search' } })
  } else {
    router.replace('/novel')
  }
}

const loading = ref(true)
const isAdmin = ref(false)
const book = ref<NovelBook | null>(null)
const chapters = ref<NovelChapterMeta[]>([])
const chFilter = ref('')
const reversed = ref(false)
const visibleLimit = ref(120)
const notice = ref('')

const filteredChapters = computed(() => {
  const list = reversed.value ? [...chapters.value].reverse() : chapters.value
  const q = chFilter.value.trim().toLowerCase()
  if (!q) return list
  return list.filter((c) => c.title.toLowerCase().includes(q))
})

const displayChapters = computed(() => filteredChapters.value.slice(0, visibleLimit.value))

async function load() {
  loading.value = true
  try {
    book.value = await api.novelBookDetail(bookId.value)
    document.title = `${book.value.title} · 藏书阁 · 一方隅`
    if (book.value.in_shelf) {
      chapters.value = await api.novelChapters(bookId.value)
    }
  } finally {
    loading.value = false
  }
}

async function downloadNow() {
  await api.novelDownload(bookId.value)
  notice.value = '已提交下载任务，稍后刷新或前往「藏书阁 - 下载任务」查看进度'
}

async function checkUpdate() {
  const res = await api.novelUpdateBook(bookId.value)
  notice.value = res.message
}

async function reparse() {
  const res = await api.novelReparse(bookId.value)
  notice.value = `重新切章完成，共 ${res.chapters_count} 章`
  await load()
}

async function removeBook() {
  if (!window.confirm(`确认从书架移除《${book.value?.title}》？`)) return
  await api.novelDeleteBook(bookId.value)
  goBack()
}

onMounted(async () => {
  api.authMe().then((r) => (isAdmin.value = r.authenticated)).catch(() => {})
  await load()
})
</script>
