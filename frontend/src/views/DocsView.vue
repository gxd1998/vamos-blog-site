<template>
  <main class="max-w-7xl mx-auto px-4 sm:px-6 pt-6 pb-10 ink-enter">
    <!-- 移动端目录展开按钮 -->
    <div class="lg:hidden mb-4 flex items-center justify-between">
      <button
        type="button"
        @click="drawerOpen = !drawerOpen"
        class="inline-flex items-center gap-2 px-3 py-1.5 rounded-sm border text-xs font-serif-cn cursor-pointer"
        style="border-color: var(--line-strong); background: var(--bg-card);"
      >
        <BookOpen class="w-3.5 h-3.5 text-[var(--seal-red)]" />
        <span>{{ drawerOpen ? '收起文稿目录' : '展开文稿目录' }}</span>
      </button>
      <span v-if="currentArticle" class="text-xs text-[var(--ink-muted)] truncate max-w-[55%]">
        {{ currentArticle.title }}
      </span>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <!-- 左栏：分类目录树（3列） -->
      <aside
        class="lg:col-span-3 lg:sticky lg:top-24 paper-card rounded-sm p-4 space-y-4"
        :class="drawerOpen ? 'block' : 'hidden lg:block'"
      >
        <div class="space-y-2.5">
          <div class="flex items-center justify-between text-xs font-serif-cn font-semibold tracking-widest text-[var(--ink-primary)]">
            <span>文 稿 卷 宗</span>
            <span class="font-mono-num text-[var(--ink-muted)]">{{ totalCount }} 篇</span>
          </div>
          <input
            v-model="filterText"
            type="text"
            placeholder="过滤目录…"
            class="w-full px-2.5 py-1.5 text-xs rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
            style="border-color: var(--line-hair);"
          />
        </div>

        <div v-if="treeLoading" class="space-y-2">
          <div v-for="i in 5" :key="i" class="h-6 rounded animate-pulse" style="background: var(--code-bg);" />
        </div>

        <div v-else class="space-y-4 max-h-[68vh] overflow-y-auto pr-1">
          <div v-for="group in filteredTree" :key="group.category_name" class="space-y-1">
            <div class="text-xs font-serif-cn font-semibold text-[var(--ink-muted)] px-1.5 py-1 flex items-center justify-between">
              <span>{{ group.category_name }}</span>
              <span class="font-mono-num text-[11px] opacity-60">{{ group.articles.length }}</span>
            </div>
            <button
              v-for="item in group.articles"
              :key="item.id"
              type="button"
              @click="openDoc(item.id)"
              class="w-full text-left px-2.5 py-1.5 rounded-sm text-xs transition cursor-pointer block truncate font-serif-cn"
              :style="
                currentId === item.id
                  ? 'background: var(--seal-red-soft); color: var(--seal-red); font-weight: 600;'
                  : 'color: var(--ink-secondary);'
              "
            >
              {{ item.title }}
            </button>
          </div>
          <div v-if="filteredTree.length === 0" class="text-xs text-center py-6 text-[var(--ink-muted)]">
            暂无匹配文稿
          </div>
        </div>
      </aside>

      <!-- 中栏：阅读正文（6列） -->
      <article class="lg:col-span-6 paper-card rounded-sm p-6 sm:p-8 min-h-[60vh]">
        <div v-if="articleLoading" class="space-y-4">
          <div class="h-8 w-2/3 rounded animate-pulse" style="background: var(--code-bg);" />
          <div class="h-48 rounded animate-pulse" style="background: var(--code-bg);" />
        </div>

        <div v-else-if="currentArticle" class="space-y-5">
          <header class="pb-4 border-b space-y-2" style="border-color: var(--line-hair);">
            <div class="flex items-center justify-between text-xs text-[var(--ink-muted)]">
              <span class="font-serif-cn text-[var(--seal-red)]">
                {{ currentArticle.category_name || '未归类随笔' }}
              </span>
              <router-link
                :to="`/article/${currentArticle.id}`"
                class="hover:text-[var(--seal-red)] font-serif-cn"
              >
                全屏阅读 ↗
              </router-link>
            </div>
            <h1 class="font-serif-cn text-2xl font-bold text-[var(--ink-primary)] leading-snug">
              {{ currentArticle.title }}
            </h1>
            <div class="text-xs font-mono-num text-[var(--ink-muted)]">
              更新于 {{ currentArticle.updated_at.slice(0, 10) }} · 约 {{ currentArticle.read_minutes || 1 }} 分钟 · {{ currentArticle.view_count }} 阅
            </div>
          </header>

          <MarkdownBody :content="currentArticle.content" @headings="headings = $event" />
        </div>

        <div v-else class="py-20 text-center space-y-2">
          <div class="font-serif-cn text-lg text-[var(--ink-primary)]">择一卷以阅</div>
          <p class="text-xs text-[var(--ink-muted)]">从左侧目录选择任意文稿，或前往笔墨台导入 Markdown。</p>
        </div>
      </article>

      <!-- 右栏：当前文稿大纲（3列） -->
      <aside class="hidden lg:block lg:col-span-3 lg:sticky lg:top-24 paper-card rounded-sm p-4 space-y-3">
        <div
          class="text-xs font-serif-cn font-semibold tracking-widest pb-2 border-b text-[var(--ink-primary)]"
          style="border-color: var(--line-hair);"
        >
          本 篇 纲 目
        </div>
        <div v-if="headings.length === 0" class="text-xs text-[var(--ink-muted)]">无子节目录</div>
        <nav v-else class="space-y-1.5 max-h-[65vh] overflow-y-auto pr-1">
          <a
            v-for="h in headings"
            :key="h.id"
            :href="`#${h.id}`"
            class="block text-xs py-1 text-[var(--ink-muted)] hover:text-[var(--seal-red)] transition truncate"
            :style="{ paddingLeft: `${(h.level - 1) * 12}px` }"
          >
            {{ h.text }}
          </a>
        </nav>
      </aside>
    </div>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { BookOpen } from 'lucide-vue-next'
import { api, type ArticleDetail, type DocsGroup } from '@/api'
import MarkdownBody from '@/components/MarkdownBody.vue'
import type { TocHeading } from '@/utils/markdown'

const route = useRoute()
const router = useRouter()

const tree = ref<DocsGroup[]>([])
const treeLoading = ref(true)
const filterText = ref('')
const drawerOpen = ref(false)

const currentId = ref<number | null>(null)
const currentArticle = ref<ArticleDetail | null>(null)
const articleLoading = ref(false)
const headings = ref<TocHeading[]>([])

const totalCount = computed(() => tree.value.reduce((acc, g) => acc + g.articles.length, 0))

const filteredTree = computed(() => {
  const q = filterText.value.trim().toLowerCase()
  if (!q) return tree.value
  return tree.value
    .map((g) => ({
      ...g,
      articles: g.articles.filter((a) => a.title.toLowerCase().includes(q)),
    }))
    .filter((g) => g.articles.length > 0)
})

async function loadDoc(id: number) {
  currentId.value = id
  articleLoading.value = true
  try {
    currentArticle.value = await api.articleDetail(id)
    document.title = `${currentArticle.value.title} · 文稿 · 一方隅`
  } catch {
    currentArticle.value = null
  } finally {
    articleLoading.value = false
  }
}

function openDoc(id: number) {
  drawerOpen.value = false
  router.replace(`/docs/${id}`)
}

watch(
  () => route.params.id,
  (id) => {
    if (id) loadDoc(Number(id))
  }
)

onMounted(async () => {
  try {
    tree.value = await api.docsTree()
    const paramId = route.params.id ? Number(route.params.id) : null
    if (paramId) {
      await loadDoc(paramId)
    } else if (tree.value.length > 0 && tree.value[0].articles.length > 0) {
      await loadDoc(tree.value[0].articles[0].id)
    }
  } finally {
    treeLoading.value = false
  }
})
</script>
