<template>
  <main class="max-w-4xl mx-auto px-4 sm:px-6 pt-8 pb-12 space-y-8 ink-enter">
    <header class="pb-5 border-b-2 flex items-end justify-between" style="border-color: var(--ink-primary);">
      <div>
        <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1">
          CHRONICLE ARCHIVE
        </div>
        <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
          编 年 归 档
        </h1>
      </div>
      <span class="text-xs font-serif-cn text-[var(--ink-muted)]">共录 {{ totalCount }} 篇</span>
    </header>

    <div v-if="loading" class="space-y-4">
      <div v-for="i in 4" :key="i" class="h-14 rounded-sm animate-pulse" style="background: var(--code-bg);" />
    </div>

    <div v-else-if="groups.length === 0" class="paper-card rounded-sm p-12 text-center text-sm font-serif-cn text-[var(--ink-muted)]">
      尚无归档文稿
    </div>

    <div v-else class="space-y-10">
      <section v-for="g in groups" :key="g.year" class="space-y-4">
        <div class="flex items-center gap-3">
          <span class="font-mono-num text-2xl font-bold text-[var(--seal-red)]">{{ g.year }}</span>
          <span class="h-px flex-1" style="background: var(--line-hair);" />
          <span class="text-xs font-mono-num text-[var(--ink-muted)]">{{ g.articles.length }} 篇</span>
        </div>

        <ul class="space-y-1 pl-4 border-l" style="border-color: var(--line-strong);">
          <li
            v-for="art in g.articles"
            :key="art.id"
            @click="$router.push(`/article/${art.id}`)"
            class="group cursor-pointer py-2.5 pl-4 -ml-[1px] border-l-2 border-transparent hover:border-[var(--seal-red)] flex flex-col sm:flex-row sm:items-center justify-between gap-1 transition"
          >
            <div class="flex items-center gap-3 min-w-0">
              <span class="font-mono-num text-xs text-[var(--ink-muted)] shrink-0">
                {{ art.created_at.slice(5, 10) }}
              </span>
              <span class="font-serif-cn text-base text-[var(--ink-primary)] group-hover:text-[var(--seal-red)] transition truncate">
                {{ art.title }}
              </span>
            </div>
            <span
              v-if="art.category_name"
              class="text-xs font-serif-cn text-[var(--ink-muted)] shrink-0 pl-12 sm:pl-0"
            >
              {{ art.category_name }}
            </span>
          </li>
        </ul>
      </section>
    </div>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api, type ArticleItem } from '@/api'

const loading = ref(true)
const groups = ref<{ year: string; articles: ArticleItem[] }[]>([])

const totalCount = computed(() => groups.value.reduce((s, g) => s + g.articles.length, 0))

onMounted(async () => {
  try {
    groups.value = await api.archive()
  } finally {
    loading.value = false
  }
})
</script>
