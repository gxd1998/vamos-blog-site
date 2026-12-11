<template>
  <main class="max-w-6xl mx-auto px-4 sm:px-6 pt-8 sm:pt-12 pb-6 space-y-10 ink-enter">
    <!-- ==================== 卷首：新中式杂志封面 × 水墨意境 ==================== -->
    <section
      class="grid grid-cols-1 md:grid-cols-12 gap-6 pb-9 border-b"
      style="border-color: var(--line-hair);"
    >
      <!-- 左侧：竖排农历节气笺条（3列） -->
      <div
        class="md:col-span-3 flex md:flex-col justify-between gap-4 md:pr-6 md:border-r"
        style="border-color: var(--line-hair);"
      >
        <div class="flex items-start gap-4">
          <router-link
            to="/calendar"
            class="writing-vertical font-serif-cn text-2xl sm:text-[28px] font-bold tracking-[0.3em] text-[var(--ink-primary)] hover:text-[var(--seal-red)] transition py-0.5"
            title="查看完整老黄历"
          >
            {{ lunar.full }}
          </router-link>
          <div class="space-y-1.5 text-xs text-[var(--ink-muted)] pt-1">
            <div class="inline-block px-2 py-0.5 rounded-[2px] font-serif-cn text-[11px] ink-seal">
              {{ lunar.seasonTerm }}
            </div>
            <div class="font-serif-cn">{{ lunar.yearCN }} · {{ lunar.zodiac }}年</div>
            <div class="font-mono-num">{{ todayStr }}</div>
            <div class="font-serif-cn">{{ lunar.weekday }}</div>
          </div>
        </div>

        <p class="hidden md:block text-xs font-serif-cn leading-relaxed text-[var(--ink-muted)]">
          {{ aiGreeting || '「一隅虽小，足以容墨香、风月与远山。」' }}
        </p>
      </div>

      <!-- 右侧：水墨诗词主视觉（9列） -->
      <div class="md:col-span-9 flex flex-col justify-between md:pl-2">
        <div class="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--ink-muted)] mb-4">
          <span class="font-mono-num tracking-[0.18em] uppercase">
            VAMOS JOURNAL · 一方隅
          </span>
          <button
            type="button"
            @click="switchPoem"
            class="inline-flex items-center gap-1.5 px-3 py-1 rounded-sm border text-xs font-serif-cn transition cursor-pointer hover:bg-[var(--seal-red-soft)]"
            style="border-color: var(--line-hair); color: var(--seal-red);"
          >
            <RefreshCw class="w-3 h-3" :class="{ 'animate-spin': poemLoading }" />
            <span>换一首诗签</span>
          </button>
        </div>

        <div
          @click="switchPoem"
          title="点击切换诗词"
          class="cursor-pointer py-2 group select-none"
        >
          <h1 class="font-serif-cn text-2xl sm:text-4xl font-bold leading-snug tracking-wide text-[var(--ink-primary)] space-y-1">
            <span class="block">{{ poem.lines[0] }}</span>
            <span
              v-if="poem.lines[1]"
              class="block font-normal text-[var(--ink-secondary)] opacity-90 text-xl sm:text-3xl pt-1"
            >
              {{ poem.lines[1] }}
            </span>
          </h1>
          <div class="mt-4 flex items-center gap-3 text-xs font-serif-cn text-[var(--ink-muted)]">
            <span class="w-8 h-[1.5px] inline-block bg-[var(--seal-red)] transition-all group-hover:w-12" />
            <span>〔{{ poem.dynasty }}〕{{ poem.author }} · 《{{ poem.title }}》</span>
          </div>
        </div>

        <!-- 卷首统计与快速入口 -->
        <div
          class="mt-7 pt-4 flex flex-wrap items-center justify-between gap-3 text-xs border-t border-dashed"
          style="border-color: var(--line-hair);"
        >
          <div class="flex items-center gap-5 font-serif-cn text-[var(--ink-muted)]">
            <span>
              录文
              <strong class="font-mono-num text-sm text-[var(--ink-primary)] ml-0.5">{{ stats.articles }}</strong>
              篇
            </span>
            <span>
              门类
              <strong class="font-mono-num text-sm text-[var(--ink-primary)] ml-0.5">{{ stats.categories }}</strong>
              辑
            </span>
            <span>
              阅览
              <strong class="font-mono-num text-sm text-[var(--ink-primary)] ml-0.5">{{ stats.views }}</strong>
              次
            </span>
          </div>

          <div class="flex items-center gap-4 font-serif-cn">
            <router-link to="/docs" class="text-[var(--seal-red)] hover:underline">
              翻阅双栏文稿 →
            </router-link>
            <router-link to="/archive" class="text-[var(--ink-muted)] hover:text-[var(--ink-primary)]">
              编年归档
            </router-link>
          </div>
        </div>
      </div>
    </section>

    <!-- ==================== 主内容：杂志目录 + 雅致边栏 ==================== -->
    <section class="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10">
      <!-- 左侧 8 列：近记目录 -->
      <div class="lg:col-span-8 space-y-5">
        <!-- 标题栏 & 分类筛选 -->
        <div class="space-y-3">
          <div
            class="flex items-center justify-between pb-3 border-b-2"
            style="border-color: var(--ink-primary);"
          >
            <h2 class="font-serif-cn text-lg font-bold tracking-[0.22em] text-[var(--ink-primary)]">
              近 记 目 录
            </h2>
            <div class="flex items-center gap-2 text-xs">
              <button
                type="button"
                @click="changeSort('latest')"
                class="px-2 py-0.5 rounded-sm cursor-pointer transition font-serif-cn"
                :class="sortMode === 'latest' ? 'text-[var(--seal-red)] font-semibold' : 'text-[var(--ink-muted)]'"
              >
                最新
              </button>
              <span class="opacity-30">/</span>
              <button
                type="button"
                @click="changeSort('hot')"
                class="px-2 py-0.5 rounded-sm cursor-pointer transition font-serif-cn"
                :class="sortMode === 'hot' ? 'text-[var(--seal-red)] font-semibold' : 'text-[var(--ink-muted)]'"
              >
                常读
              </button>
            </div>
          </div>

          <!-- 分类胶囊 + 行内搜索 -->
          <div class="flex flex-wrap items-center justify-between gap-2.5">
            <div class="flex items-center gap-1.5 flex-wrap text-xs">
              <button
                type="button"
                @click="selectCategory(null)"
                class="px-3 py-1 rounded-sm border cursor-pointer transition font-serif-cn"
                :style="
                  activeCat === null
                    ? 'background: var(--ink-primary); color: var(--bg-paper); border-color: var(--ink-primary);'
                    : 'border-color: var(--line-hair); color: var(--ink-muted);'
                "
              >
                全部
              </button>
              <button
                v-for="cat in categories"
                :key="cat.id"
                type="button"
                @click="selectCategory(cat.id)"
                class="px-3 py-1 rounded-sm border cursor-pointer transition font-serif-cn"
                :style="
                  activeCat === cat.id
                    ? 'background: var(--seal-red); color: #f7f4ee; border-color: var(--seal-red);'
                    : 'border-color: var(--line-hair); color: var(--ink-muted);'
                "
              >
                {{ cat.name }}
                <span v-if="cat.article_count" class="font-mono-num opacity-70 ml-0.5">{{ cat.article_count }}</span>
              </button>
            </div>

            <div class="relative w-full sm:w-48">
              <Search class="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--ink-faint)]" />
              <input
                v-model="keyword"
                type="text"
                placeholder="筛选文稿…"
                class="w-full pl-8 pr-3 py-1 text-xs rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)] text-[var(--ink-primary)] placeholder:text-[var(--ink-faint)]"
                style="border-color: var(--line-hair);"
                @keyup.enter="loadArticles(1)"
              />
            </div>
          </div>
        </div>

        <!-- 骨架屏 -->
        <div v-if="loading" class="space-y-4 py-4">
          <div
            v-for="i in 4"
            :key="i"
            class="h-24 rounded-sm animate-pulse"
            style="background: var(--code-bg);"
          />
        </div>

        <!-- 空状态 -->
        <div
          v-else-if="articles.length === 0"
          class="paper-card rounded-sm p-10 text-center space-y-2"
        >
          <div class="font-serif-cn text-base text-[var(--ink-secondary)]">案头尚无匹配文稿</div>
          <p class="text-xs text-[var(--ink-muted)]">
            可前往
            <router-link to="/admin" class="text-[var(--seal-red)] underline">笔墨台</router-link>
            拖拽导入本地 Markdown 文件。
          </p>
        </div>

        <!-- 杂志目录式文章列表 -->
        <div v-else class="divide-y" style="border-color: var(--line-hair);">
          <article
            v-for="(art, idx) in articles"
            :key="art.id"
            @click="$router.push(`/article/${art.id}`)"
            class="py-5 group cursor-pointer flex items-start justify-between gap-4 transition hover:pl-1.5"
            style="border-color: var(--line-hair);"
          >
            <div class="space-y-2 min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-2 text-xs text-[var(--ink-muted)]">
                <span class="font-mono-num text-[var(--ink-faint)]">
                  {{ String((page - 1) * pageSize + idx + 1).padStart(2, '0') }}
                </span>
                <span
                  v-if="art.is_top"
                  class="px-1.5 py-0.2 rounded-[2px] text-[11px] font-serif-cn ink-seal"
                >
                  置顶
                </span>
                <span v-if="art.category_name" class="font-serif-cn text-[var(--seal-red)]">
                  {{ art.category_name }}
                </span>
                <span class="opacity-40">·</span>
                <span class="font-mono-num">{{ art.created_at.slice(0, 10) }}</span>
                <span class="opacity-40">·</span>
                <span class="font-mono-num">约 {{ art.read_minutes || 1 }} 分钟</span>
                <span
                  v-if="art.is_visible === 0 || art.status === 0"
                  class="px-1.5 py-0.2 rounded-sm text-[11px]"
                  style="background: var(--celadon-soft); color: var(--celadon);"
                >
                  {{ art.status === 0 ? '草稿' : '私密' }}
                </span>
              </div>

              <h3 class="font-serif-cn text-lg sm:text-xl font-bold text-[var(--ink-primary)] group-hover:text-[var(--seal-red)] transition leading-snug">
                {{ art.title }}
              </h3>

              <p v-if="art.summary" class="text-sm text-[var(--ink-muted)] leading-relaxed line-clamp-2">
                {{ art.summary }}
              </p>

              <div v-if="art.tags?.length" class="flex flex-wrap gap-1.5 pt-0.5">
                <span
                  v-for="t in art.tags"
                  :key="t.id"
                  class="text-[11px] px-2 py-0.5 rounded-sm text-[var(--ink-muted)]"
                  style="background: var(--code-bg);"
                >
                  # {{ t.name }}
                </span>
              </div>
            </div>

            <div class="hidden sm:flex flex-col items-end justify-between shrink-0 pt-1 text-xs text-[var(--ink-muted)]">
              <span class="font-serif-cn group-hover:text-[var(--seal-red)] transition">阅 →</span>
              <span class="font-mono-num mt-6 opacity-70">{{ art.view_count }} 阅</span>
            </div>
          </article>
        </div>

        <!-- 分页 -->
        <div v-if="total > pageSize" class="flex items-center justify-between pt-4 text-xs">
          <button
            type="button"
            :disabled="page <= 1"
            @click="loadArticles(page - 1)"
            class="px-3.5 py-1.5 rounded-sm border cursor-pointer disabled:opacity-35 font-serif-cn"
            style="border-color: var(--line-hair);"
          >
            ← 上一页
          </button>
          <span class="font-mono-num text-[var(--ink-muted)]">
            第 {{ page }} / {{ Math.ceil(total / pageSize) }} 页
          </span>
          <button
            type="button"
            :disabled="page * pageSize >= total"
            @click="loadArticles(page + 1)"
            class="px-3.5 py-1.5 rounded-sm border cursor-pointer disabled:opacity-35 font-serif-cn"
            style="border-color: var(--line-hair);"
          >
            下一页 →
          </button>
        </div>
      </div>

      <!-- 右侧 4 列：今日天象 / 时令黄历 / 二期雅集 -->
      <aside class="lg:col-span-4 space-y-5">
        <!-- 今日天象笺卡 -->
        <router-link
          to="/weather"
          class="paper-card paper-card-hover block rounded-sm p-5 space-y-3"
        >
          <div
            class="flex items-center justify-between pb-2.5 border-b text-xs font-serif-cn tracking-widest"
            style="border-color: var(--line-hair);"
          >
            <span class="text-[var(--ink-primary)] font-semibold">今日天象</span>
            <span class="text-[var(--celadon)]">{{ weather?.city || '巩义' }} →</span>
          </div>

          <div v-if="weather" class="space-y-2.5">
            <div class="flex items-baseline justify-between">
              <span class="font-mono-num text-3xl font-light text-[var(--ink-primary)]">
                {{ weather.temp }}°C
              </span>
              <span class="text-xs text-[var(--ink-muted)]">
                {{ weather.text }} · 体感 {{ weather.feelsLike }}° · 湿 {{ weather.humidity }}%
              </span>
            </div>
            <p class="text-xs font-serif-cn leading-relaxed text-[var(--ink-muted)]">
              {{ weather.summary || `${weather.windDir}${weather.windScale}级，点此查看 24 小时与 15 日预报。` }}
            </p>
          </div>
          <div v-else class="text-xs text-[var(--ink-muted)] py-2 font-serif-cn">
            点此查看实时天象、15日预报与生活指数 →
          </div>
        </router-link>

        <!-- 时令老黄历速览 -->
        <router-link
          to="/calendar"
          class="paper-card paper-card-hover block rounded-sm p-5 space-y-3"
        >
          <div
            class="flex items-center justify-between pb-2.5 border-b text-xs font-serif-cn tracking-widest"
            style="border-color: var(--line-hair);"
          >
            <span class="text-[var(--ink-primary)] font-semibold">时令黄历</span>
            <span class="text-[var(--seal-red)]">{{ lunar.full }} →</span>
          </div>

          <div v-if="almanac" class="space-y-2 text-xs">
            <div class="flex items-start gap-2">
              <span class="px-1.5 py-0.5 rounded-[2px] text-[11px] font-serif-cn shrink-0" style="background: var(--celadon-soft); color: var(--celadon);">
                宜
              </span>
              <span class="text-[var(--ink-secondary)] leading-relaxed line-clamp-2">{{ almanac.yi || '诸事顺遂' }}</span>
            </div>
            <div class="flex items-start gap-2">
              <span class="px-1.5 py-0.5 rounded-[2px] text-[11px] font-serif-cn shrink-0" style="background: var(--seal-red-soft); color: var(--seal-red);">
                忌
              </span>
              <span class="text-[var(--ink-muted)] leading-relaxed line-clamp-2">{{ almanac.ji || '无' }}</span>
            </div>
          </div>
          <div v-else class="text-xs text-[var(--ink-muted)] font-serif-cn">
            {{ lunar.yearCN }} {{ lunar.full }} · 点击查每日宜忌与十二时辰 →
          </div>
        </router-link>

        <!-- 方隅雅集入口（听雨 · 藏书） -->
        <div class="paper-card rounded-sm p-5 space-y-3">
          <div
            class="flex items-center justify-between pb-2.5 border-b text-xs font-serif-cn tracking-widest"
            style="border-color: var(--line-hair);"
          >
            <span class="text-[var(--ink-primary)] font-semibold">方隅雅集</span>
            <span class="text-[var(--seal-red)] font-serif-cn">已启</span>
          </div>
          <div class="space-y-2 text-xs font-serif-cn">
            <router-link
              to="/music"
              class="flex items-center justify-between py-1.5 text-[var(--ink-secondary)] hover:text-[var(--seal-red)] transition"
            >
              <span class="flex items-center gap-2.5">
                <Music class="w-3.5 h-3.5 shrink-0 text-[var(--celadon)]" />
                <span>听雨 · 留声机</span>
              </span>
              <span class="shrink-0">进入 →</span>
            </router-link>
            <router-link
              to="/novel"
              class="flex items-center justify-between py-1.5 text-[var(--ink-secondary)] hover:text-[var(--seal-red)] transition"
            >
              <span class="flex items-center gap-2.5">
                <BookOpen class="w-3.5 h-3.5 shrink-0 text-[var(--celadon)]" />
                <span>藏书阁 · 追更书架</span>
              </span>
              <span class="shrink-0">进入 →</span>
            </router-link>
            <router-link
              to="/chronicle"
              class="flex items-center justify-between py-1.5 text-[var(--ink-secondary)] hover:text-[var(--seal-red)] transition"
            >
              <span class="flex items-center gap-2.5">
                <Film class="w-3.5 h-3.5 shrink-0 text-[var(--celadon)]" />
                <span>阅历墙 · 书影音游</span>
              </span>
              <span class="shrink-0">进入 →</span>
            </router-link>
          </div>
        </div>
      </aside>
    </section>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { BookOpen, Film, Music, RefreshCw, Search } from 'lucide-vue-next'
import { api, type ArticleItem, type Category, type Poem } from '@/api'
import { formatDateISO, getLunarDetail } from '@/utils/lunar'
import { getMinutelyLocationParam, resolveDefaultCity } from '@/utils/weatherCity'

const now = new Date()
const lunar = computed(() => getLunarDetail(now))
const todayStr = computed(() => formatDateISO(now))

const poem = ref<Poem>({
  index: 0,
  title: '和子由渑池怀旧',
  dynasty: '宋',
  author: '苏轼',
  lines: ['人生到处知何似，应似飞鸿踏雪泥。', '泥上偶然留指爪，鸿飞那复计东西。'],
})
const poemLoading = ref(false)
const stats = ref({ articles: 0, categories: 0, tags: 0, views: 0 })
const categories = ref<Category[]>([])
const articles = ref<ArticleItem[]>([])
const loading = ref(true)
const page = ref(1)
const pageSize = 10
const total = ref(0)
const activeCat = ref<number | null>(null)
const sortMode = ref<'latest' | 'hot'>('latest')
const keyword = ref('')

const weather = ref<any>(null)
const aiGreeting = ref('')
const almanac = ref<any>(null)

async function switchPoem() {
  poemLoading.value = true
  try {
    poem.value = await api.poem(poem.value.index)
  } catch {
    // 保留当前诗词
  } finally {
    poemLoading.value = false
  }
}

async function loadArticles(targetPage = 1) {
  loading.value = true
  page.value = targetPage
  try {
    const res = await api.articles({
      page: page.value,
      page_size: pageSize,
      category_id: activeCat.value ?? undefined,
      sort: sortMode.value,
      keyword: keyword.value.trim() || undefined,
    })
    articles.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function selectCategory(catId: number | null) {
  activeCat.value = catId
  loadArticles(1)
}

function changeSort(mode: 'latest' | 'hot') {
  sortMode.value = mode
  loadArticles(1)
}

let kwTimer: number | undefined
watch(keyword, () => {
  window.clearTimeout(kwTimer)
  kwTimer = window.setTimeout(() => loadArticles(1), 300)
})

onMounted(async () => {
  api.stats().then((s) => (stats.value = s)).catch(() => {})
  api.categories().then((c) => (categories.value = c)).catch(() => {})
  loadArticles(1)

  // 加载天气与 AI 提醒（首次按 IP 定位，失败兜底巩义）
  try {
    const cityObj = await resolveDefaultCity()
    const [nowRes, minRes] = await Promise.allSettled([
      api.weatherNow(cityObj.id),
      api.weatherMinutely(getMinutelyLocationParam(cityObj)),
    ])
    if (nowRes.status === 'fulfilled' && nowRes.value.data?.now) {
      const n = nowRes.value.data.now
      const summary =
        minRes.status === 'fulfilled' ? minRes.value.data?.summary || '' : ''
      weather.value = {
        city: cityObj.name,
        temp: n.temp,
        text: n.text,
        feelsLike: n.feelsLike,
        humidity: n.humidity,
        windDir: n.windDir,
        windScale: n.windScale,
        summary,
      }
      if (summary) aiGreeting.value = `「${summary}」`
    }
  } catch {
    // 忽略未配置天气情况
  }

  // 加载今日老黄历简览
  api.calendarDaily(todayStr.value).then((res) => {
    if (res.data) almanac.value = res.data
  }).catch(() => {})
})
</script>
