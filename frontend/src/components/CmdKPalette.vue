<template>
  <Teleport to="body">
    <div
      v-if="open"
      class="fixed inset-0 z-50 flex items-start justify-center pt-[12vh] px-4"
      style="background: rgba(15, 13, 10, 0.56); backdrop-filter: blur(5px);"
      @click.self="$emit('close')"
    >
      <div
        class="w-full max-w-xl rounded-lg overflow-hidden shadow-2xl border ink-enter"
        style="background: var(--bg-card-solid); border-color: var(--line-strong);"
      >
        <div class="flex items-center gap-3 px-4 py-3 border-b" style="border-color: var(--line-hair);">
          <Search class="w-4 h-4 text-[var(--ink-muted)] shrink-0" />
          <input
            ref="inputRef"
            v-model="query"
            type="text"
            placeholder="寻文检索标题、内容，或跳转页面…"
            class="w-full bg-transparent text-sm outline-none text-[var(--ink-primary)] placeholder:text-[var(--ink-faint)]"
            @keydown.esc="$emit('close')"
          />
          <button
            type="button"
            @click="$emit('close')"
            class="text-xs px-1.5 py-0.5 rounded border font-mono-num text-[var(--ink-muted)] cursor-pointer"
            style="border-color: var(--line-hair);"
          >
            ESC
          </button>
        </div>

        <div class="max-h-80 overflow-y-auto p-2 space-y-1">
          <!-- 快捷页面跳转 -->
          <div class="px-2.5 pt-1 pb-1 text-[11px] font-serif-cn tracking-widest text-[var(--ink-muted)]">
            快速前往
          </div>
          <button
            v-for="nav in filteredNavs"
            :key="nav.to"
            type="button"
            @click="go(nav.to)"
            class="w-full flex items-center justify-between px-3 py-2 rounded-md text-left text-sm transition cursor-pointer hover:bg-[var(--seal-red-soft)]"
          >
            <span class="font-serif-cn text-[var(--ink-primary)]">{{ nav.label }}</span>
            <span class="text-xs text-[var(--ink-muted)]">{{ nav.desc }}</span>
          </button>

          <!-- 文章检索结果 -->
          <div class="px-2.5 pt-3 pb-1 text-[11px] font-serif-cn tracking-widest text-[var(--ink-muted)] flex items-center justify-between">
            <span>文稿索引</span>
            <span v-if="loading" class="text-[11px]">检索中…</span>
          </div>
          <div v-if="!loading && results.length === 0" class="px-3 py-4 text-center text-xs text-[var(--ink-muted)]">
            未寻得匹配文稿
          </div>
          <button
            v-for="art in results"
            :key="art.id"
            type="button"
            @click="go(`/article/${art.id}`)"
            class="w-full flex items-center justify-between gap-3 px-3 py-2.5 rounded-md text-left transition cursor-pointer hover:bg-[var(--seal-red-soft)]"
          >
            <div class="min-w-0">
              <div class="text-sm font-serif-cn font-medium text-[var(--ink-primary)] truncate">
                {{ art.title }}
              </div>
              <div class="text-xs text-[var(--ink-muted)] truncate mt-0.5">
                {{ art.summary }}
              </div>
            </div>
            <span
              v-if="art.category_name"
              class="shrink-0 text-xs px-2 py-0.5 rounded-sm"
              style="background: var(--celadon-soft); color: var(--celadon);"
            >
              {{ art.category_name }}
            </span>
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from 'lucide-vue-next'
import { api, type ArticleItem } from '@/api'
import { isTopLevelPath, navigateTopLevel } from '@/router'

const props = defineProps<{ open: boolean }>()
const emit = defineEmits<{ (e: 'close'): void }>()

const router = useRouter()
const inputRef = ref<HTMLInputElement | null>(null)
const query = ref('')
const loading = ref(false)
const results = ref<ArticleItem[]>([])

const quickNavs = [
  { to: '/', label: '卷首 · 一方隅', desc: '首页与诗词' },
  { to: '/docs', label: '文稿 · 双栏目录', desc: '文档阅读模式' },
  { to: '/music', label: '听雨 · 留声机', desc: '私藏音乐与歌词' },
  { to: '/novel', label: '藏书 · 小说书架', desc: '阅读与番茄追更' },
  { to: '/chronicle', label: '阅历 · 书影音游', desc: '个人打分与短评' },
  { to: '/homelab', label: '器物架 · Homelab', desc: '私人服务与探针（登录可见）' },
  { to: '/archive', label: '归档 · 编年录', desc: '按时间浏览' },
  { to: '/weather', label: '天象 · 实时天气', desc: '预报与 AI 简报' },
  { to: '/calendar', label: '时令 · 老黄历', desc: '农历与时辰宜忌' },
  { to: '/admin', label: '笔墨台 · 个人管理', desc: '拖拽导入 .md' },
]

const filteredNavs = computed(() => {
  const q = query.value.trim().toLowerCase()
  if (!q) return quickNavs
  return quickNavs.filter(
    (n) => n.label.toLowerCase().includes(q) || n.desc.toLowerCase().includes(q)
  )
})

let debounceTimer: number | undefined

async function searchArticles() {
  loading.value = true
  try {
    const res = await api.articles({ keyword: query.value.trim(), page_size: 8 })
    results.value = res.items
  } catch {
    results.value = []
  } finally {
    loading.value = false
  }
}

watch(
  () => props.open,
  async (val) => {
    if (val) {
      query.value = ''
      await nextTick()
      inputRef.value?.focus()
      searchArticles()
    }
  }
)

watch(query, () => {
  window.clearTimeout(debounceTimer)
  debounceTimer = window.setTimeout(searchArticles, 220)
})

function go(path: string) {
  emit('close')
  if (isTopLevelPath(path)) {
    navigateTopLevel(path)
  } else {
    router.push(path)
  }
}
</script>
