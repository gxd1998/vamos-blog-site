<template>
  <main class="max-w-6xl mx-auto px-4 sm:px-6 pt-8 pb-14 space-y-7 ink-enter">
    <!-- 顶部栏 -->
    <header class="pb-5 border-b-2 flex flex-wrap items-end justify-between gap-4" style="border-color: var(--ink-primary);">
      <div>
        <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1 flex items-center gap-2">
          <span>BOOK PAVILION</span>
          <span
            class="inline-flex items-center gap-1 px-2 py-0.2 rounded-full text-[11px]"
            :style="
              dlHealthy
                ? 'background: var(--celadon-soft); color: var(--celadon);'
                : 'background: var(--seal-red-soft); color: var(--seal-red);'
            "
          >
            <span class="w-1.5 h-1.5 rounded-full bg-current" />
            {{ dlHealthy ? '番茄追更在线' : '下载器离线' }}
          </span>
        </div>
        <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
          藏 书 阁
        </h1>
      </div>

      <div class="flex flex-wrap items-center gap-2 text-xs">
        <span
          v-if="isAdmin"
          class="px-2.5 py-1.5 rounded-sm border font-serif-cn text-[11px]"
          style="border-color: var(--line-hair); color: var(--celadon);"
          title="已登录馆主口令，阅读进度跨设备自动同步"
        >
          馆主书签 · 跨端同步
        </span>
        <button
          v-else
          type="button"
          @click="openReaderModal"
          class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--seal-red)]"
          style="border-color: var(--line-strong); color: var(--ink-secondary);"
          title="每台设备独立记录阅读进度，也可设置书签名用于换机同步"
        >
          {{ readerLabel ? `书签：${readerLabel}` : '个人书签' }}
        </button>
        <button
          v-if="isAdmin"
          type="button"
          @click="checkAllUpdates"
          :disabled="checkingAll"
          class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--seal-red)] disabled:opacity-50"
          style="border-color: var(--line-strong); color: var(--ink-secondary);"
        >
          {{ checkingAll ? '检查追更中…' : '全架检查追更' }}
        </button>
        <label
          v-if="isAdmin"
          class="px-3 py-1.5 rounded-sm font-serif-cn ink-seal cursor-pointer"
        >
          {{ importingLocal ? '切章入库中…' : '+ 导入 TXT/EPUB' }}
          <input type="file" accept=".txt,.epub" class="hidden" @change="onImportLocal" />
        </label>
      </div>
    </header>

    <!-- 提示条 -->
    <div
      v-if="toast"
      class="px-4 py-2.5 rounded-sm border text-xs font-serif-cn flex items-center justify-between"
      style="background: var(--celadon-soft); border-color: var(--celadon); color: var(--ink-primary);"
    >
      <span>{{ toast }}</span>
      <button type="button" @click="toast = ''" class="cursor-pointer opacity-70">×</button>
    </div>

    <!-- 模式切换 Tab -->
    <div class="flex flex-wrap items-center justify-between gap-3 border-b pb-2.5" style="border-color: var(--line-hair);">
      <div class="flex items-center gap-6 text-sm font-serif-cn">
        <button
          type="button"
          @click="switchTab('shelf')"
          class="pb-2 -mb-[11px] border-b-2 transition cursor-pointer"
          :class="tab === 'shelf' ? 'border-[var(--seal-red)] text-[var(--seal-red)] font-semibold' : 'border-transparent text-[var(--ink-muted)]'"
        >
          书架 ({{ books.length }})
        </button>
        <button
          type="button"
          @click="switchTab('search')"
          class="pb-2 -mb-[11px] border-b-2 transition cursor-pointer"
          :class="tab === 'search' ? 'border-[var(--seal-red)] text-[var(--seal-red)] font-semibold' : 'border-transparent text-[var(--ink-muted)]'"
        >
          寻书入阁
        </button>
        <button
          type="button"
          @click="openJobsTab"
          class="pb-2 -mb-[11px] border-b-2 transition cursor-pointer flex items-center gap-1.5"
          :class="tab === 'jobs' ? 'border-[var(--seal-red)] text-[var(--seal-red)] font-semibold' : 'border-transparent text-[var(--ink-muted)]'"
        >
          <span>下载任务</span>
          <span
            v-if="activeJobsCount > 0"
            class="px-1.5 py-0.2 rounded-full text-[11px] font-mono-num ink-seal"
          >
            {{ activeJobsCount }}
          </span>
        </button>
      </div>

      <div v-if="tab === 'shelf'" class="relative w-full sm:w-52">
        <Search class="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--ink-muted)]" />
        <input
          v-model="shelfFilter"
          type="text"
          placeholder="筛选书名或作者…"
          class="w-full pl-8 pr-3 py-1 text-xs rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
          style="border-color: var(--line-hair);"
        />
      </div>
    </div>

    <!-- ==================== Tab 1: 本地书架 ==================== -->
    <section v-if="tab === 'shelf'">
      <div v-if="loadingBooks" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div v-for="i in 6" :key="i" class="h-36 rounded-sm animate-pulse" style="background: var(--code-bg);" />
      </div>

      <div v-else-if="filteredBooks.length === 0" class="paper-card rounded-sm p-12 text-center space-y-2">
        <div class="font-serif-cn text-base text-[var(--ink-primary)]">书架空空如也</div>
        <p class="text-xs text-[var(--ink-muted)]">可切至「寻书入阁」搜索番茄小说，或点击右上角导入本地 TXT / EPUB。</p>
      </div>

      <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
        <article
          v-for="book in filteredBooks"
          :key="book.book_id"
          class="paper-card paper-card-hover rounded-sm p-4 flex gap-4 group"
        >
          <!-- 封面 -->
          <router-link
            :to="`/novel/book/${book.book_id}`"
            class="w-20 h-28 rounded-[3px] overflow-hidden shrink-0 border relative flex items-center justify-center"
            style="border-color: var(--line-hair); background: linear-gradient(155deg, #2d4347, #1c1a17);"
          >
            <img
              v-if="book.cover_url"
              :src="book.cover_url"
              :alt="book.title"
              loading="lazy"
              class="w-full h-full object-cover transition duration-300 group-hover:scale-105"
            />
            <div v-else class="p-2 text-center font-serif-cn text-xs text-[#ece5d8] leading-snug">
              {{ book.title.slice(0, 8) }}
            </div>
          </router-link>

          <!-- 书籍信息 -->
          <div class="min-w-0 flex-1 flex flex-col justify-between">
            <div class="space-y-1">
              <router-link
                :to="`/novel/book/${book.book_id}`"
                class="font-serif-cn font-bold text-base text-[var(--ink-primary)] group-hover:text-[var(--seal-red)] transition line-clamp-1 block"
              >
                {{ book.title }}
              </router-link>
              <div class="text-xs text-[var(--ink-muted)] truncate">
                {{ book.author || '佚名' }} ·
                <span class="font-mono-num">{{ book.chapters_count || 0 }} 章</span>
              </div>
              <div class="text-xs font-serif-cn" style="color: var(--celadon);">
                <template v-if="book.progress_chapter">
                  读至第 {{ book.progress_chapter }} 章
                  <span v-if="book.chapters_count" class="font-mono-num opacity-75">
                    ({{ Math.min(100, Math.round((book.progress_chapter / book.chapters_count) * 100)) }}%)
                  </span>
                </template>
                <template v-else-if="book.download_status === 'downloading'">正在下载解析中…</template>
                <template v-else>尚未展卷</template>
              </div>
            </div>

            <div class="flex items-center gap-2 pt-2 text-xs">
              <router-link
                v-if="(book.chapters_count || 0) > 0"
                :to="`/novel/read/${book.book_id}/${book.progress_chapter || 1}`"
                class="px-3 py-1 rounded-sm font-serif-cn ink-seal"
              >
                {{ book.progress_chapter ? '续读' : '展卷' }}
              </router-link>
              <router-link
                :to="`/novel/book/${book.book_id}`"
                class="px-2.5 py-1 rounded-sm border font-serif-cn hover:border-[var(--seal-red)]"
                style="border-color: var(--line-hair); color: var(--ink-secondary);"
              >
                目录
              </router-link>
              <button
                v-if="!book.book_id.startsWith('local_')"
                type="button"
                @click="updateOne(book)"
                class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--celadon)]"
                style="border-color: var(--line-hair); color: var(--ink-muted);"
                title="检查并追更最新章节"
              >
                追更
              </button>
            </div>
          </div>
        </article>
      </div>
    </section>

    <!-- ==================== Tab 2: 寻书入阁 ==================== -->
    <section v-else-if="tab === 'search'" class="space-y-5">
      <form @submit.prevent="doSearch" class="flex gap-2 max-w-xl">
        <input
          v-model="searchQuery"
          type="text"
          placeholder="输入书名或作者名，直连番茄书库检索…"
          class="flex-1 px-3.5 py-2 text-sm rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
          style="border-color: var(--line-strong);"
        />
        <button
          type="submit"
          :disabled="searching"
          class="px-5 py-2 rounded-sm text-sm font-serif-cn ink-seal cursor-pointer disabled:opacity-50"
        >
          {{ searching ? '寻书中…' : '检索' }}
        </button>
      </form>

      <div v-if="searchResults.length > 0" class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div
          v-for="item in searchResults"
          :key="item.book_id"
          class="paper-card rounded-sm p-4 flex gap-4"
        >
          <img
            v-if="item.cover_url"
            :src="item.cover_url"
            :alt="item.title"
            class="w-16 h-24 object-cover rounded-[2px] shrink-0 border"
            style="border-color: var(--line-hair);"
          />
          <div class="min-w-0 flex-1 flex flex-col justify-between space-y-2">
            <div>
              <router-link
                :to="{ path: `/novel/book/${item.book_id}`, query: { from: 'search' } }"
                class="font-serif-cn font-bold text-base text-[var(--ink-primary)] hover:text-[var(--seal-red)] truncate block"
              >
                {{ item.title }}
              </router-link>
              <div class="text-xs text-[var(--ink-muted)] mt-0.5">
                {{ item.author }}
                <span v-if="item.word_count" class="font-mono-num"> · {{ (item.word_count / 10000).toFixed(1) }} 万字</span>
              </div>
              <p class="text-xs text-[var(--ink-muted)] line-clamp-2 mt-1.5 leading-relaxed">
                {{ item.description || '暂无简介' }}
              </p>
            </div>
            <div class="flex items-center gap-2 text-xs">
              <button
                type="button"
                @click="downloadRemote(item)"
                class="px-3 py-1 rounded-sm font-serif-cn ink-seal cursor-pointer"
              >
                加入书架并下载
              </button>
              <router-link
                :to="{ path: `/novel/book/${item.book_id}`, query: { from: 'search' } }"
                class="px-2.5 py-1 rounded-sm border font-serif-cn"
                style="border-color: var(--line-hair); color: var(--ink-muted);"
              >
                详情
              </router-link>
            </div>
          </div>
        </div>
      </div>
      <div v-else-if="searchedOnce && !searching" class="paper-card rounded-sm p-10 text-center text-xs text-[var(--ink-muted)]">
        未检索到相关书籍，换个关键词试试。
      </div>
    </section>

    <!-- ==================== Tab 3: 下载任务 ==================== -->
    <section v-else class="space-y-4">
      <div class="flex items-center justify-between text-xs">
        <span class="text-[var(--ink-muted)] font-serif-cn">展示最近 50 条下载与追更任务（进行中时自动刷新）</span>
        <div class="flex gap-2">
          <button
            type="button"
            @click="loadJobs"
            class="px-3 py-1 rounded-sm border cursor-pointer"
            style="border-color: var(--line-hair);"
          >
            刷新
          </button>
          <button
            type="button"
            @click="clearFailed"
            class="px-3 py-1 rounded-sm border text-[var(--seal-red)] cursor-pointer"
            style="border-color: var(--line-hair);"
          >
            清理失败记录
          </button>
        </div>
      </div>

      <div class="paper-card rounded-sm divide-y" style="border-color: var(--line-hair);">
        <div
          v-for="job in jobs"
          :key="job.id"
          class="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs"
          style="border-color: var(--line-hair);"
        >
          <div class="space-y-1 min-w-0">
            <div class="flex items-center gap-2">
              <span
                class="px-1.5 py-0.5 rounded-[2px] font-mono-num text-[11px]"
                :style="jobBadgeStyle(job.status)"
              >
                {{ job.status }}
              </span>
              <span class="font-serif-cn font-semibold text-sm text-[var(--ink-primary)] truncate">
                {{ job.book_title || `书籍 #${job.book_id}` }}
              </span>
            </div>
            <div v-if="job.message" class="text-[var(--seal-red)]">{{ job.message }}</div>
          </div>
          <div class="flex items-center gap-4 shrink-0 font-mono-num text-[var(--ink-muted)]">
            <span>{{ job.progress_percent }}%</span>
            <span>{{ job.updated_at?.slice(5, 16) }}</span>
          </div>
        </div>
        <div v-if="jobs.length === 0" class="p-8 text-center text-xs text-[var(--ink-muted)]">
          暂无任务记录
        </div>
      </div>
    </section>
    <!-- 访客书签同步名弹窗 -->
    <Teleport to="body">
      <div
        v-if="readerModalOpen"
        class="fixed inset-0 z-50 flex items-center justify-center p-4"
        style="background: rgba(12, 11, 9, 0.55); backdrop-filter: blur(4px);"
        @click.self="readerModalOpen = false"
      >
        <div
          class="w-full max-w-sm rounded-sm border p-6 space-y-4 shadow-2xl"
          style="background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);"
        >
          <div class="flex items-center justify-between">
            <h3 class="font-serif-cn font-bold text-base">个人阅读书签</h3>
            <button type="button" @click="readerModalOpen = false" class="text-xs opacity-60 cursor-pointer">关闭</button>
          </div>
          <p class="text-xs leading-relaxed text-[var(--ink-muted)]">
            每台手机默认独立记录阅读进度，互不干扰。如果你希望在换手机或电脑时同步自己的进度，可以设置一个专属书签名（中英文皆可）。
          </p>
          <input
            v-model="readerInput"
            type="text"
            maxlength="24"
            placeholder="例如：小明（留空则仅本机独立记录）"
            class="w-full px-3 py-2 text-sm rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
            @keyup.enter="saveReaderName"
          />
          <div class="flex items-center justify-between gap-2 pt-1 text-xs">
            <button
              type="button"
              @click="resetReaderToFresh"
              class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer text-[var(--ink-muted)] hover:text-[var(--seal-red)]"
              style="border-color: var(--line-hair);"
            >
              清空进度重来
            </button>
            <div class="flex items-center gap-2">
              <button
                type="button"
                @click="readerModalOpen = false"
                class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer"
                style="border-color: var(--line-hair);"
              >
                取消
              </button>
              <button
                type="button"
                @click="saveReaderName"
                class="px-4 py-1.5 rounded-sm font-serif-cn ink-seal cursor-pointer"
              >
                确认切换
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Search } from 'lucide-vue-next'
import { api, type NovelBook, type NovelJob } from '@/api'
import { getReaderLabel, setReaderSyncName } from '@/utils/readerId'

const SEARCH_CACHE_KEY = 'vamos-novel-search-cache'

const route = useRoute()
const router = useRouter()

const initTab = (route.query.tab === 'search' || route.query.tab === 'jobs'
  ? route.query.tab
  : 'shelf') as 'shelf' | 'search' | 'jobs'

const tab = ref<'shelf' | 'search' | 'jobs'>(initTab)
const isAdmin = ref(false)
const dlHealthy = ref(false)
const toast = ref('')
const readerLabel = ref(getReaderLabel())
const readerModalOpen = ref(false)
const readerInput = ref('')

function openReaderModal() {
  readerInput.value = readerLabel.value
  readerModalOpen.value = true
}

async function saveReaderName() {
  const res = setReaderSyncName(readerInput.value)
  readerLabel.value = res.label
  readerModalOpen.value = false
  toast.value = res.label
    ? `已切换至书签「${res.label}」，相同书签名可在其他设备同步进度`
    : '已重置为本机独立书签，所有进度已归零'
  await loadBooks()
}

async function resetReaderToFresh() {
  const res = setReaderSyncName('')
  readerLabel.value = res.label
  readerModalOpen.value = false
  toast.value = '已生成全新本机书签，所有书籍进度已归零'
  await loadBooks()
}

const books = ref<NovelBook[]>([])
const loadingBooks = ref(true)
const shelfFilter = ref('')

const searchQuery = ref(typeof route.query.q === 'string' ? route.query.q : '')
const searching = ref(false)
const searchedOnce = ref(false)
const searchResults = ref<NovelBook[]>([])

function syncRouteQuery(nextTab: 'shelf' | 'search' | 'jobs', q?: string) {
  const query: Record<string, string> = {}
  if (nextTab !== 'shelf') query.tab = nextTab
  if (nextTab === 'search' && q && q.trim()) query.q = q.trim()
  router.replace({ path: '/novel', query })
}

function switchTab(nextTab: 'shelf' | 'search' | 'jobs') {
  tab.value = nextTab
  syncRouteQuery(nextTab, nextTab === 'search' ? searchQuery.value : undefined)
}

const jobs = ref<NovelJob[]>([])
const checkingAll = ref(false)
const importingLocal = ref(false)

const filteredBooks = computed(() => {
  const q = shelfFilter.value.trim().toLowerCase()
  if (!q) return books.value
  return books.value.filter(
    (b) =>
      b.title.toLowerCase().includes(q) || (b.author || '').toLowerCase().includes(q)
  )
})

const activeJobsCount = computed(
  () => jobs.value.filter((j) => j.status === 'queued' || j.status === 'running').length
)

function jobBadgeStyle(status: string) {
  if (status === 'done') return 'background: var(--celadon-soft); color: var(--celadon);'
  if (status === 'failed') return 'background: var(--seal-red-soft); color: var(--seal-red);'
  return 'background: var(--code-bg); color: var(--ink-primary);'
}

async function loadBooks() {
  loadingBooks.value = true
  try {
    books.value = await api.novelBooks()
  } finally {
    loadingBooks.value = false
  }
}

async function loadJobs() {
  try {
    jobs.value = await api.novelJobs()
  } catch {
    // 忽略
  }
}

function openJobsTab() {
  switchTab('jobs')
  loadJobs()
}

async function doSearch() {
  const q = searchQuery.value.trim()
  if (!q) return
  syncRouteQuery('search', q)
  searching.value = true
  searchedOnce.value = true
  try {
    const res = await api.novelSearch(q)
    searchResults.value = res
    sessionStorage.setItem(SEARCH_CACHE_KEY, JSON.stringify({ q, results: res }))
  } finally {
    searching.value = false
  }
}

async function downloadRemote(item: NovelBook) {
  try {
    await api.novelDownload(item.book_id)
    toast.value = `已提交《${item.title}》下载任务，可在「下载任务」中查看进度`
    await loadBooks()
    await loadJobs()
  } catch (err: any) {
    toast.value = err.message || '提交下载失败'
  }
}

async function updateOne(book: NovelBook) {
  try {
    const res = await api.novelUpdateBook(book.book_id)
    toast.value = `《${book.title}》：${res.message}`
    if (res.updated) await loadJobs()
  } catch (err: any) {
    toast.value = err.message || '追更检查失败'
  }
}

async function checkAllUpdates() {
  checkingAll.value = true
  try {
    const res = await api.novelUpdateAll()
    toast.value = `全架检查完成：提交 ${res.submitted} 本追更，${res.up_to_date} 本已是最新`
    await loadJobs()
  } catch (err: any) {
    toast.value = err.message || '全架追更失败'
  } finally {
    checkingAll.value = false
  }
}

async function onImportLocal(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  importingLocal.value = true
  try {
    const fd = new FormData()
    fd.append('file', file)
    const res = await api.novelImportLocal(fd)
    toast.value = `导入成功：《${res.title}》共切分 ${res.chapters_count} 章`
    await loadBooks()
  } catch (err: any) {
    toast.value = err.message || '导入失败'
  } finally {
    importingLocal.value = false
    input.value = ''
  }
}

async function clearFailed() {
  const res = await api.novelClearFailedJobs()
  toast.value = `已清理 ${res.deleted} 条失败任务`
  await loadJobs()
}

let pollTimer: number | undefined

onMounted(async () => {
  api.authMe().then((r) => (isAdmin.value = r.authenticated)).catch(() => {})
  api.novelHealth().then((r) => (dlHealthy.value = r.healthy)).catch(() => {})

  // 从详情页左滑返回搜索结果页时，优先秒还原缓存结果
  if (tab.value === 'search' && searchQuery.value.trim()) {
    try {
      const cached = JSON.parse(sessionStorage.getItem(SEARCH_CACHE_KEY) || 'null')
      if (cached && cached.q === searchQuery.value.trim() && Array.isArray(cached.results)) {
        searchResults.value = cached.results
        searchedOnce.value = true
      } else {
        doSearch()
      }
    } catch {
      doSearch()
    }
  }

  await Promise.all([loadBooks(), loadJobs()])
  pollTimer = window.setInterval(() => {
    if (activeJobsCount.value > 0) {
      loadJobs()
      loadBooks()
    }
  }, 5000)
})

onUnmounted(() => {
  if (pollTimer) window.clearInterval(pollTimer)
})
</script>
