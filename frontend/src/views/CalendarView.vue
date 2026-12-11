<template>
  <main class="max-w-6xl mx-auto px-4 sm:px-6 pt-8 pb-12 space-y-8 ink-enter">
    <header class="pb-5 border-b-2 flex flex-wrap items-end justify-between gap-4" style="border-color: var(--ink-primary);">
      <div>
        <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1">
          LUNAR ALMANAC
        </div>
        <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
          时 令 老 黄 历
        </h1>
      </div>
      <div class="flex items-center gap-2 text-xs">
        <button
          type="button"
          @click="jumpToday"
          class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--seal-red)] hover:text-[var(--seal-red)]"
          style="border-color: var(--line-strong);"
        >
          回到今日
        </button>
      </div>
    </header>

    <div class="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
      <!-- 左侧 7 列：月历网格 -->
      <section class="lg:col-span-7 paper-card rounded-sm p-5 space-y-4">
        <div class="flex items-center justify-between pb-3 border-b" style="border-color: var(--line-hair);">
          <button
            type="button"
            @click="shiftMonth(-1)"
            class="p-1.5 rounded-sm border cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-hair);"
          >
            <ChevronLeft class="w-4 h-4" />
          </button>
          <div class="font-serif-cn text-lg font-bold tracking-widest text-[var(--ink-primary)]">
            {{ viewYear }} 年 {{ viewMonth + 1 }} 月
          </div>
          <button
            type="button"
            @click="shiftMonth(1)"
            class="p-1.5 rounded-sm border cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-hair);"
          >
            <ChevronRight class="w-4 h-4" />
          </button>
        </div>

        <!-- 星期头 -->
        <div class="grid grid-cols-7 text-center text-xs font-serif-cn text-[var(--ink-muted)] pb-1">
          <span v-for="w in ['日', '一', '二', '三', '四', '五', '六']" :key="w">{{ w }}</span>
        </div>

        <!-- 日期格子 -->
        <div class="grid grid-cols-7 gap-1.5">
          <button
            v-for="cell in calendarCells"
            :key="cell.iso"
            type="button"
            @click="selectDate(cell.date)"
            class="py-2.5 px-1 rounded-sm border text-center transition cursor-pointer flex flex-col items-center justify-center gap-0.5"
            :class="{ 'opacity-35': !cell.inMonth }"
            :style="
              cell.iso === selectedIso
                ? 'background: var(--seal-red); color: #f7f4ee; border-color: var(--seal-red);'
                : cell.iso === todayIso
                  ? 'border-color: var(--seal-red); background: var(--seal-red-soft);'
                  : 'border-color: var(--line-hair);'
            "
          >
            <span class="font-mono-num text-sm font-semibold">{{ cell.day }}</span>
            <span
              class="text-[11px] font-serif-cn truncate max-w-full"
              :style="
                cell.iso === selectedIso
                  ? 'color: rgba(247,244,238,0.9);'
                  : cell.term
                    ? 'color: var(--seal-red); font-weight: 600;'
                    : 'color: var(--ink-muted);'
              "
            >
              {{ cell.lunarLabel }}
            </span>
          </button>
        </div>
      </section>

      <!-- 右侧 5 列：当日黄历详情 -->
      <section class="lg:col-span-5 space-y-5">
        <div class="paper-card rounded-sm p-6 space-y-4">
          <div class="flex items-start justify-between border-b pb-4" style="border-color: var(--line-hair);">
            <div>
              <div class="font-mono-num text-xs text-[var(--ink-muted)]">{{ selectedIso }} · {{ selectedLunar.weekday }}</div>
              <div class="font-serif-cn text-3xl font-bold text-[var(--ink-primary)] mt-1">
                {{ selectedLunar.full }}
              </div>
              <div class="text-xs font-serif-cn text-[var(--ink-muted)] mt-1">
                {{ selectedLunar.yearCN }}（{{ selectedLunar.zodiac }}年） · {{ selectedLunar.seasonTerm }}
              </div>
            </div>
            <div class="ink-seal px-2.5 py-2 rounded-[3px] writing-vertical font-serif-cn text-xs font-bold">
              {{ selectedLunar.term || selectedLunar.seasonTerm }}
            </div>
          </div>

          <div v-if="almanacLoading" class="h-32 rounded animate-pulse" style="background: var(--code-bg);" />

          <div v-else-if="almanacError" class="text-xs text-[var(--ink-muted)] py-2">
            {{ almanacError }}（基础公农历已由本地算法精准呈现）
          </div>

          <div v-else-if="dailyAlmanac" class="space-y-4 text-xs">
            <div v-if="dailyAlmanac.yinli" class="font-serif-cn text-[var(--ink-secondary)]">
              阴历：{{ dailyAlmanac.yinli }}
            </div>

            <!-- 宜 -->
            <div class="p-3.5 rounded-sm space-y-1.5" style="background: var(--celadon-soft);">
              <div class="font-serif-cn font-bold text-sm" style="color: var(--celadon);">宜</div>
              <div class="text-[var(--ink-primary)] leading-relaxed">{{ dailyAlmanac.yi || '诸事皆宜' }}</div>
            </div>

            <!-- 忌 -->
            <div class="p-3.5 rounded-sm space-y-1.5" style="background: var(--seal-red-soft);">
              <div class="font-serif-cn font-bold text-sm" style="color: var(--seal-red);">忌</div>
              <div class="text-[var(--ink-primary)] leading-relaxed">{{ dailyAlmanac.ji || '无' }}</div>
            </div>

            <div class="grid grid-cols-2 gap-3 pt-1 text-[var(--ink-muted)]">
              <div v-if="dailyAlmanac.wuxing">
                <span class="font-serif-cn text-[var(--ink-primary)]">五行：</span>{{ dailyAlmanac.wuxing }}
              </div>
              <div v-if="dailyAlmanac.chongsha">
                <span class="font-serif-cn text-[var(--ink-primary)]">冲煞：</span>{{ dailyAlmanac.chongsha }}
              </div>
              <div v-if="dailyAlmanac.jishen" class="col-span-2">
                <span class="font-serif-cn text-[var(--ink-primary)]">吉神宜趋：</span>{{ dailyAlmanac.jishen }}
              </div>
              <div v-if="dailyAlmanac.xiongshen" class="col-span-2">
                <span class="font-serif-cn text-[var(--ink-primary)]">凶神宜忌：</span>{{ dailyAlmanac.xiongshen }}
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- 十二时辰宜忌 -->
    <section v-if="hourlyAlmanac.length > 0" class="paper-card rounded-sm p-5 space-y-4">
      <div class="flex items-center justify-between pb-2.5 border-b text-xs font-serif-cn tracking-widest" style="border-color: var(--line-hair);">
        <span class="font-semibold text-[var(--ink-primary)]">十 二 时 辰 宜 忌</span>
        <span class="font-mono-num text-[var(--ink-muted)]">{{ selectedIso }}</span>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div
          v-for="h in hourlyAlmanac"
          :key="h.hours"
          class="p-3 rounded-sm border space-y-1.5 text-xs"
          style="border-color: var(--line-hair);"
        >
          <div class="flex items-center justify-between">
            <span class="font-serif-cn font-bold text-[var(--ink-primary)]">{{ h.des || h.hours }}</span>
            <span class="font-mono-num text-[11px] text-[var(--ink-muted)]">{{ h.hours }}</span>
          </div>
          <div class="text-[var(--celadon)] truncate" :title="h.yi">宜：{{ h.yi || '—' }}</div>
          <div class="text-[var(--seal-red)] truncate" :title="h.ji">忌：{{ h.ji || '—' }}</div>
        </div>
      </div>
    </section>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import { api } from '@/api'
import { formatDateISO, getLunarDetail } from '@/utils/lunar'

const today = new Date()
const todayIso = formatDateISO(today)

const viewYear = ref(today.getFullYear())
const viewMonth = ref(today.getMonth())
const selectedDate = ref(new Date(today.getFullYear(), today.getMonth(), today.getDate()))

const selectedIso = computed(() => formatDateISO(selectedDate.value))
const selectedLunar = computed(() => getLunarDetail(selectedDate.value))

const almanacLoading = ref(false)
const almanacError = ref('')
const dailyAlmanac = ref<any>(null)
const hourlyAlmanac = ref<any[]>([])

const calendarCells = computed(() => {
  const first = new Date(viewYear.value, viewMonth.value, 1)
  const startOffset = first.getDay()
  const cells = []
  for (let i = 0; i < 42; i++) {
    const d = new Date(viewYear.value, viewMonth.value, 1 - startOffset + i)
    const lunar = getLunarDetail(d)
    cells.push({
      date: d,
      iso: formatDateISO(d),
      day: d.getDate(),
      inMonth: d.getMonth() === viewMonth.value,
      lunarLabel: lunar.shortLabel,
      term: lunar.term,
    })
  }
  return cells
})

async function loadAlmanac(iso: string) {
  almanacLoading.value = true
  almanacError.value = ''
  try {
    const [dRes, hRes] = await Promise.allSettled([
      api.calendarDaily(iso),
      api.calendarHours(iso),
    ])
    if (dRes.status === 'fulfilled') {
      dailyAlmanac.value = dRes.value.data || null
    } else {
      dailyAlmanac.value = null
      almanacError.value = dRes.reason?.message || '暂未获取到老黄历详情'
    }
    hourlyAlmanac.value = hRes.status === 'fulfilled' ? hRes.value.data || [] : []
  } finally {
    almanacLoading.value = false
  }
}

function selectDate(d: Date) {
  selectedDate.value = d
  viewYear.value = d.getFullYear()
  viewMonth.value = d.getMonth()
  loadAlmanac(formatDateISO(d))
}

function shiftMonth(delta: number) {
  const next = new Date(viewYear.value, viewMonth.value + delta, 1)
  viewYear.value = next.getFullYear()
  viewMonth.value = next.getMonth()
}

function jumpToday() {
  selectDate(new Date(today.getFullYear(), today.getMonth(), today.getDate()))
}

onMounted(() => loadAlmanac(selectedIso.value))
</script>
