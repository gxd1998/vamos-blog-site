<template>
  <main class="max-w-6xl mx-auto px-4 sm:px-6 pt-8 pb-14 space-y-7 ink-enter">
    <!-- 顶部栏 -->
    <header class="pb-5 border-b-2 flex flex-wrap items-end justify-between gap-4" style="border-color: var(--ink-primary);">
      <div>
        <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1">
          MEDIA CHRONICLE
        </div>
        <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
          阅 历 墙
        </h1>
      </div>

      <div class="flex flex-wrap items-center gap-4 text-xs">
        <div class="hidden sm:flex items-center gap-3 font-serif-cn text-[var(--ink-muted)]">
          <span>共录 <strong class="font-mono-num text-[var(--ink-primary)]">{{ stats.total }}</strong> 部</span>
          <span>·</span>
          <span>在途 <strong class="font-mono-num text-[var(--celadon)]">{{ stats.by_status.doing || 0 }}</strong></span>
          <span>·</span>
          <span>已阅 <strong class="font-mono-num text-[var(--seal-red)]">{{ stats.by_status.done || 0 }}</strong></span>
        </div>
        <button
          v-if="isAdmin"
          type="button"
          @click="openCreate"
          class="px-3.5 py-1.5 rounded-sm font-serif-cn ink-seal cursor-pointer"
        >
          + 记一笔
        </button>
      </div>
    </header>

    <!-- 筛选条 -->
    <section class="flex flex-wrap items-center justify-between gap-3 text-xs">
      <div class="flex flex-wrap items-center gap-1.5">
        <button
          v-for="cat in categoryTabs"
          :key="cat.value"
          type="button"
          @click="activeCat = cat.value; load()"
          class="px-3 py-1 rounded-sm border font-serif-cn cursor-pointer transition"
          :style="
            activeCat === cat.value
              ? 'background: var(--ink-primary); color: var(--bg-paper); border-color: var(--ink-primary);'
              : 'border-color: var(--line-hair); color: var(--ink-muted);'
          "
        >
          {{ cat.label }}
          <span v-if="cat.value && stats.by_category[cat.value]" class="font-mono-num opacity-70 ml-0.5">
            {{ stats.by_category[cat.value] }}
          </span>
        </button>

        <span class="mx-1 opacity-25">|</span>

        <button
          v-for="st in statusTabs"
          :key="st.value"
          type="button"
          @click="activeStatus = st.value; load()"
          class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer transition"
          :style="
            activeStatus === st.value
              ? 'background: var(--seal-red); color: #f7f4ee; border-color: var(--seal-red);'
              : 'border-color: var(--line-hair); color: var(--ink-muted);'
          "
        >
          {{ st.label }}
        </button>
      </div>

      <input
        v-model="keyword"
        type="text"
        placeholder="搜片名、游戏名、短评…"
        class="w-full sm:w-48 px-3 py-1 rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
        style="border-color: var(--line-hair);"
        @keyup.enter="load"
      />
    </section>

    <!-- 列表 -->
    <div v-if="loading" class="grid grid-cols-1 md:grid-cols-2 gap-5">
      <div v-for="i in 4" :key="i" class="h-44 rounded-sm animate-pulse" style="background: var(--code-bg);" />
    </div>

    <div v-else-if="items.length === 0" class="paper-card rounded-sm p-12 text-center space-y-2">
      <div class="font-serif-cn text-base text-[var(--ink-primary)]">卷中尚留空白</div>
      <p class="text-xs text-[var(--ink-muted)] font-serif-cn">
        {{ isAdmin ? '点右上角「+ 记一笔」，记录一款打通的游戏、一部好番或一本书。' : '暂未收录相关作品。' }}
      </p>
    </div>

    <section v-else class="grid grid-cols-1 md:grid-cols-2 gap-5">
      <article
        v-for="item in items"
        :key="item.id"
        class="paper-card paper-card-hover rounded-sm p-4 sm:p-5 flex gap-4 group"
      >
        <!-- 海报封面 -->
        <div
          class="w-24 h-34 sm:w-28 sm:h-40 rounded-[3px] overflow-hidden shrink-0 border flex flex-col items-center justify-center p-2 text-center relative"
          style="border-color: var(--line-hair); background: linear-gradient(155deg, #2a3d3b, #191816);"
        >
          <img
            v-if="item.cover_url"
            :src="item.cover_url"
            :alt="item.title"
            loading="lazy"
            class="absolute inset-0 w-full h-full object-cover transition duration-300 group-hover:scale-105"
          />
          <template v-else>
            <span class="px-1.5 py-0.5 rounded-[2px] text-[10px] ink-seal mb-2">
              {{ categoryName(item.category) }}
            </span>
            <span class="font-serif-cn text-xs text-[#ece5d8] leading-snug line-clamp-3">
              {{ item.title }}
            </span>
          </template>
        </div>

        <!-- 信息与短评 -->
        <div class="min-w-0 flex-1 flex flex-col justify-between gap-2">
          <div class="space-y-2">
            <div class="flex items-start justify-between gap-2">
              <div class="min-w-0">
                <h2 class="font-serif-cn font-bold text-base sm:text-lg text-[var(--ink-primary)] leading-snug">
                  {{ item.title }}
                </h2>
                <div class="text-xs text-[var(--ink-muted)] mt-0.5 truncate">
                  <span>{{ categoryName(item.category) }}</span>
                  <span v-if="item.creator"> · {{ item.creator }}</span>
                </div>
              </div>
              <span
                class="shrink-0 px-2 py-0.5 rounded-[2px] text-[11px] font-serif-cn"
                :style="statusStyle(item.status)"
              >
                {{ statusLabel(item.category, item.status) }}
              </span>
            </div>

            <!-- 朱砂小印评分（1–5） -->
            <div v-if="item.rating > 0" class="flex items-center gap-1" :title="`${item.rating} / 5 印`">
              <span
                v-for="n in 5"
                :key="n"
                class="w-4 h-4 rounded-[2px] text-[10px] font-serif-cn flex items-center justify-center transition"
                :style="
                  n <= item.rating
                    ? 'background: var(--seal-red); color: #f7f4ee;'
                    : 'border: 1px solid var(--line-hair); color: var(--ink-faint);'
                "
              >
                印
              </span>
              <span class="ml-1.5 font-mono-num text-xs text-[var(--ink-muted)]">{{ item.rating }}.0</span>
            </div>

            <p v-if="item.review" class="text-xs sm:text-sm font-serif-cn text-[var(--ink-secondary)] leading-relaxed line-clamp-3">
              「{{ item.review }}」
            </p>
          </div>

          <div class="flex items-center justify-between pt-2 border-t text-xs text-[var(--ink-muted)]" style="border-color: var(--line-hair);">
            <span class="font-mono-num">{{ item.finished_at || item.created_at.slice(0, 10) }}</span>
            <div v-if="isAdmin" class="flex items-center gap-2.5">
              <button type="button" @click="openEdit(item)" class="hover:text-[var(--ink-primary)] cursor-pointer">编辑</button>
              <button type="button" @click="removeItem(item)" class="text-[var(--seal-red)] hover:underline cursor-pointer">删除</button>
            </div>
          </div>
        </div>
      </article>
    </section>

    <!-- 新增 / 编辑弹窗 -->
    <Teleport to="body">
      <div
        v-if="modalOpen"
        class="fixed inset-0 z-50 flex items-center justify-center p-4"
        style="background: rgba(12, 11, 9, 0.62); backdrop-filter: blur(4px);"
        @click.self="modalOpen = false"
      >
        <form
          @submit.prevent="submitForm"
          class="w-full max-w-lg rounded-sm border shadow-2xl p-6 space-y-4 text-xs"
          style="background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);"
        >
          <div class="flex items-center justify-between pb-3 border-b" style="border-color: var(--line-hair);">
            <span class="font-serif-cn font-bold text-base">{{ form.id ? '修录阅历' : '新记一部作品' }}</span>
            <button type="button" @click="modalOpen = false" class="cursor-pointer text-[var(--ink-muted)]">关闭</button>
          </div>

          <input
            v-model="form.title"
            type="text"
            required
            placeholder="作品名称（如：黑神话：悟空 / 剑来 / 进击的巨人）"
            class="w-full px-3 py-2 text-sm font-serif-cn rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
          />

          <div class="grid grid-cols-2 gap-3">
            <select v-model="form.category" class="px-2.5 py-2 rounded-sm border bg-transparent" style="border-color: var(--line-hair);">
              <option value="game">游戏</option>
              <option value="anime">番剧</option>
              <option value="movie">影视</option>
              <option value="book">书籍</option>
            </select>
            <select v-model="form.status" class="px-2.5 py-2 rounded-sm border bg-transparent" style="border-color: var(--line-hair);">
              <option value="done">{{ statusLabel(form.category, 'done') }}</option>
              <option value="doing">{{ statusLabel(form.category, 'doing') }}</option>
              <option value="want">{{ statusLabel(form.category, 'want') }}</option>
            </select>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <input
              v-model="form.creator"
              type="text"
              placeholder="作者 / 导演 / 工作室（可选）"
              class="px-3 py-1.5 rounded-sm border bg-transparent outline-none"
              style="border-color: var(--line-hair);"
            />
            <input
              v-model="form.finished_at"
              type="date"
              class="px-3 py-1.5 rounded-sm border bg-transparent outline-none font-mono-num"
              style="border-color: var(--line-hair);"
            />
          </div>

          <!-- 朱砂印章评分选择 -->
          <div class="flex items-center justify-between p-2.5 rounded-sm border" style="border-color: var(--line-hair);">
            <span class="font-serif-cn text-[var(--ink-muted)]">个人评印：</span>
            <div class="flex items-center gap-1.5">
              <button
                v-for="n in 5"
                :key="n"
                type="button"
                @click="form.rating = form.rating === n ? 0 : n"
                class="w-6 h-6 rounded-[2px] font-serif-cn text-xs cursor-pointer transition"
                :style="
                  n <= form.rating
                    ? 'background: var(--seal-red); color: #f7f4ee;'
                    : 'border: 1px solid var(--line-strong); color: var(--ink-muted);'
                "
              >
                印
              </button>
              <span class="font-mono-num ml-1 w-8 text-right">{{ form.rating }} 分</span>
            </div>
          </div>

          <div class="space-y-1.5">
            <input
              v-model="form.cover_url"
              type="text"
              placeholder="海报封面外链 URL（或下方直接上传本地图片）"
              class="w-full px-3 py-1.5 rounded-sm border bg-transparent outline-none"
              style="border-color: var(--line-hair);"
            />
            <input type="file" accept="image/*" @change="onPickCover" class="w-full text-[11px]" />
          </div>

          <textarea
            v-model="form.review"
            rows="3"
            placeholder="写一两句真情实感的短评…"
            class="w-full p-3 rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)] leading-relaxed"
            style="border-color: var(--line-hair);"
          />

          <button
            type="submit"
            :disabled="saving"
            class="w-full py-2.5 rounded-sm font-serif-cn text-sm ink-seal cursor-pointer disabled:opacity-50"
          >
            {{ saving ? '落印中…' : '保存至阅历墙' }}
          </button>
        </form>
      </div>
    </Teleport>
  </main>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { api, type ChronicleItem } from '@/api'

const categoryTabs = [
  { value: '', label: '全部' },
  { value: 'game', label: '游戏' },
  { value: 'anime', label: '番剧' },
  { value: 'movie', label: '影视' },
  { value: 'book', label: '书籍' },
]

const statusTabs = [
  { value: '', label: '全部状态' },
  { value: 'doing', label: '进行中' },
  { value: 'done', label: '已阅' },
  { value: 'want', label: '想看' },
]

const isAdmin = ref(false)
const loading = ref(true)
const items = ref<ChronicleItem[]>([])
const stats = ref<{ total: number; by_category: Record<string, number>; by_status: Record<string, number> }>({
  total: 0,
  by_category: {},
  by_status: {},
})

const activeCat = ref('')
const activeStatus = ref('')
const keyword = ref('')

const modalOpen = ref(false)
const saving = ref(false)
const coverFile = ref<File | null>(null)
const form = reactive({
  id: null as number | null,
  title: '',
  category: 'game' as ChronicleItem['category'],
  status: 'done' as ChronicleItem['status'],
  rating: 5,
  creator: '',
  review: '',
  finished_at: '',
  cover_url: '',
})

function categoryName(c: string) {
  return ({ game: '游戏', anime: '番剧', movie: '影视', book: '书籍' } as Record<string, string>)[c] || c
}

function statusLabel(cat: string, st: string) {
  if (cat === 'game') return ({ want: '想玩', doing: '在玩', done: '通关' } as any)[st] || st
  if (cat === 'book') return ({ want: '想读', doing: '在读', done: '读过' } as any)[st] || st
  return ({ want: '想看', doing: '在看', done: '看过' } as any)[st] || st
}

function statusStyle(st: string) {
  if (st === 'doing') return 'background: var(--celadon-soft); color: var(--celadon);'
  if (st === 'done') return 'background: var(--seal-red-soft); color: var(--seal-red);'
  return 'background: var(--code-bg); color: var(--ink-muted);'
}

async function load() {
  loading.value = true
  try {
    const res = await api.chronicleList({
      category: activeCat.value || undefined,
      status: activeStatus.value || undefined,
      keyword: keyword.value.trim() || undefined,
    })
    items.value = res.items
    stats.value = res.stats
  } finally {
    loading.value = false
  }
}

function openCreate() {
  Object.assign(form, {
    id: null,
    title: '',
    category: (activeCat.value as any) || 'game',
    status: 'done',
    rating: 5,
    creator: '',
    review: '',
    finished_at: new Date().toISOString().slice(0, 10),
    cover_url: '',
  })
  coverFile.value = null
  modalOpen.value = true
}

function openEdit(item: ChronicleItem) {
  Object.assign(form, {
    id: item.id,
    title: item.title,
    category: item.category,
    status: item.status,
    rating: item.rating,
    creator: item.creator || '',
    review: item.review || '',
    finished_at: item.finished_at || '',
    cover_url: item.cover_url || '',
  })
  coverFile.value = null
  modalOpen.value = true
}

function onPickCover(e: Event) {
  const input = e.target as HTMLInputElement
  coverFile.value = input.files?.[0] || null
}

async function submitForm() {
  if (!form.title.trim()) return
  saving.value = true
  try {
    const fd = new FormData()
    fd.append('title', form.title.trim())
    fd.append('category', form.category)
    fd.append('status', form.status)
    fd.append('rating', String(form.rating))
    fd.append('creator', form.creator.trim())
    fd.append('review', form.review.trim())
    fd.append('finished_at', form.finished_at.trim())
    fd.append('cover_url', form.cover_url.trim())
    if (coverFile.value) fd.append('cover_file', coverFile.value)

    if (form.id) {
      await api.adminUpdateChronicle(form.id, fd)
    } else {
      await api.adminCreateChronicle(fd)
    }
    modalOpen.value = false
    await load()
  } finally {
    saving.value = false
  }
}

async function removeItem(item: ChronicleItem) {
  if (!window.confirm(`确认删除《${item.title}》？`)) return
  await api.adminDeleteChronicle(item.id)
  await load()
}

let kwTimer: number | undefined
watch(keyword, () => {
  window.clearTimeout(kwTimer)
  kwTimer = window.setTimeout(load, 280)
})

onMounted(() => {
  api.authMe().then((r) => (isAdmin.value = r.authenticated)).catch(() => {})
  load()
})
</script>
