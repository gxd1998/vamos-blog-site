<template>
  <div>
    <!-- 顶部阅读进度墨线 -->
    <div
      class="fixed top-16 left-0 z-30 h-[2px] transition-all duration-150"
      :style="{ width: `${scrollProgress}%`, background: 'var(--seal-red)' }"
    />

    <main class="max-w-6xl mx-auto px-4 sm:px-6 pt-8 pb-10 ink-enter">
      <div v-if="loading" class="max-w-3xl mx-auto space-y-4 py-8">
        <div class="h-10 w-2/3 rounded-sm animate-pulse" style="background: var(--code-bg);" />
        <div class="h-64 rounded-sm animate-pulse" style="background: var(--code-bg);" />
      </div>

      <div v-else-if="errorMsg" class="max-w-2xl mx-auto paper-card rounded-sm p-10 text-center space-y-4">
        <div class="font-serif-cn text-lg text-[var(--ink-primary)]">{{ errorMsg }}</div>
        <router-link to="/" class="inline-block text-xs text-[var(--seal-red)] underline font-serif-cn">
          ← 返回一方隅卷首
        </router-link>
      </div>

      <div v-else-if="article" class="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <!-- 主文稿（9列） -->
        <article class="lg:col-span-9 paper-card rounded-sm p-6 sm:p-10 space-y-6">
          <!-- 面包屑 -->
          <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--ink-muted)]">
            <div class="flex items-center gap-2">
              <router-link to="/" class="hover:text-[var(--seal-red)] transition font-serif-cn">卷首</router-link>
              <span>/</span>
              <span v-if="article.category_name" class="text-[var(--seal-red)] font-serif-cn">{{ article.category_name }}</span>
              <span v-else class="font-serif-cn">随笔</span>
            </div>
            <router-link
              :to="`/docs/${article.id}`"
              class="hover:text-[var(--seal-red)] transition font-serif-cn"
            >
              切换双栏文档模式 →
            </router-link>
          </div>

          <!-- 标题与元信息 -->
          <header class="pb-6 border-b space-y-4" style="border-color: var(--line-hair);">
            <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold leading-snug text-[var(--ink-primary)]">
              {{ article.title }}
            </h1>
            <div class="flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-[var(--ink-muted)] font-mono-num">
              <span>录于 {{ article.created_at.slice(0, 10) }}</span>
              <span v-if="article.updated_at && article.updated_at.slice(0,10) !== article.created_at.slice(0,10)">
                修于 {{ article.updated_at.slice(0, 10) }}
              </span>
              <span>约 {{ article.read_minutes || 1 }} 分钟</span>
              <span>{{ article.view_count }} 次阅览</span>
            </div>
            <div v-if="article.tags?.length" class="flex flex-wrap gap-1.5">
              <span
                v-for="t in article.tags"
                :key="t.id"
                class="text-xs px-2.5 py-0.5 rounded-sm text-[var(--ink-secondary)]"
                style="background: var(--code-bg);"
              >
                # {{ t.name }}
              </span>
            </div>
          </header>

          <!-- 正文 -->
          <MarkdownBody :content="article.content" @headings="headings = $event" />

          <!-- 底部赏赞与上下篇 -->
          <footer class="pt-8 mt-8 border-t space-y-6" style="border-color: var(--line-hair);">
            <div class="flex items-center justify-center">
              <button
                type="button"
                @click="onLike"
                class="inline-flex items-center gap-2 px-5 py-2 rounded-sm border text-xs font-serif-cn tracking-widest transition cursor-pointer"
                :style="
                  article.liked
                    ? 'background: var(--seal-red); color: #f7f4ee; border-color: var(--seal-red);'
                    : 'border-color: var(--line-strong); color: var(--ink-primary);'
                "
              >
                <Heart class="w-3.5 h-3.5" :class="{ 'fill-current': article.liked }" />
                <span>{{ article.liked ? '已赏墨' : '赏墨一赞' }}</span>
                <span class="font-mono-num">({{ article.like_count }})</span>
              </button>
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
              <router-link
                v-if="article.prev"
                replace
                :to="`/article/${article.prev.id}`"
                class="p-3.5 rounded-sm border transition hover:border-[var(--seal-red)]"
                style="border-color: var(--line-hair);"
              >
                <div class="text-[var(--ink-muted)] font-serif-cn mb-1">← 上一篇</div>
                <div class="font-serif-cn font-semibold text-[var(--ink-primary)] truncate">
                  {{ article.prev.title }}
                </div>
              </router-link>
              <div v-else />

              <router-link
                v-if="article.next"
                replace
                :to="`/article/${article.next.id}`"
                class="p-3.5 rounded-sm border text-right transition hover:border-[var(--seal-red)]"
                style="border-color: var(--line-hair);"
              >
                <div class="text-[var(--ink-muted)] font-serif-cn mb-1">下一篇 →</div>
                <div class="font-serif-cn font-semibold text-[var(--ink-primary)] truncate">
                  {{ article.next.title }}
                </div>
              </router-link>
            </div>
          </footer>
        </article>

        <!-- 右侧悬浮大纲 TOC（3列） -->
        <aside class="hidden lg:block lg:col-span-3">
          <div class="sticky top-24 paper-card rounded-sm p-5 space-y-3">
            <div
              class="text-xs font-serif-cn font-semibold tracking-widest pb-2 border-b text-[var(--ink-primary)]"
              style="border-color: var(--line-hair);"
            >
              文 稿 大 纲
            </div>
            <div v-if="headings.length === 0" class="text-xs text-[var(--ink-muted)]">
              本文无子节标题
            </div>
            <nav v-else class="space-y-1.5 max-h-[65vh] overflow-y-auto pr-1">
              <a
                v-for="h in headings"
                :key="h.id"
                :href="`#${h.id}`"
                class="block text-xs py-1 transition hover:text-[var(--seal-red)] truncate"
                :class="activeHeading === h.id ? 'text-[var(--seal-red)] font-semibold' : 'text-[var(--ink-muted)]'"
                :style="{ paddingLeft: `${(h.level - 1) * 12}px` }"
              >
                {{ h.text }}
              </a>
            </nav>
          </div>
        </aside>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Heart } from 'lucide-vue-next'
import { api, type ArticleDetail } from '@/api'
import MarkdownBody from '@/components/MarkdownBody.vue'
import type { TocHeading } from '@/utils/markdown'

const route = useRoute()
const loading = ref(true)
const errorMsg = ref('')
const article = ref<ArticleDetail | null>(null)
const headings = ref<TocHeading[]>([])
const activeHeading = ref('')
const scrollProgress = ref(0)

async function loadArticle(id: number) {
  loading.value = true
  errorMsg.value = ''
  try {
    const data = await api.articleDetail(id)
    article.value = data
    document.title = `${data.title} · 一方隅`
  } catch (err: any) {
    errorMsg.value = err.message || '加载文稿失败'
    article.value = null
  } finally {
    loading.value = false
  }
}

async function onLike() {
  if (!article.value) return
  try {
    const res = await api.toggleLike(article.value.id)
    article.value.liked = res.liked
    article.value.like_count = res.like_count
  } catch {
    // 忽略
  }
}

function onScroll() {
  const doc = document.documentElement
  const max = doc.scrollHeight - doc.clientHeight
  scrollProgress.value = max > 0 ? Math.min(100, Math.round((doc.scrollTop / max) * 100)) : 0

  for (let i = headings.value.length - 1; i >= 0; i--) {
    const el = document.getElementById(headings.value[i].id)
    if (el && el.getBoundingClientRect().top <= 120) {
      activeHeading.value = headings.value[i].id
      break
    }
  }
}

watch(
  () => route.params.id,
  (id) => {
    if (id) loadArticle(Number(id))
  },
  { immediate: true }
)

onMounted(() => window.addEventListener('scroll', onScroll, { passive: true }))
onUnmounted(() => window.removeEventListener('scroll', onScroll))
</script>
