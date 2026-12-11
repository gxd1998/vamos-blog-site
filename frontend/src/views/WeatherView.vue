<template>
  <main class="max-w-5xl mx-auto px-4 sm:px-6 pt-8 pb-12 space-y-6 ink-enter">
    <!-- 顶部标题 + 城市切换 -->
    <header class="pb-5 border-b-2 flex flex-col sm:flex-row sm:items-end justify-between gap-4" style="border-color: var(--ink-primary);">
      <div>
        <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1">
          CELESTIAL WEATHER
        </div>
        <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
          天 象 记 · {{ city.name }}
        </h1>
      </div>

      <!-- 城市搜索与 IP 定位 -->
      <div class="relative w-full sm:w-80">
        <div class="flex items-center gap-1.5">
          <div class="relative flex-1">
            <Search class="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-[var(--ink-muted)]" />
            <input
              v-model="cityQuery"
              type="text"
              placeholder="搜索切换城市（如：郑州）"
              class="w-full pl-8 pr-3 py-1.5 text-xs rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
              style="border-color: var(--line-strong);"
              @keyup.enter="searchCity"
            />
          </div>
          <button
            type="button"
            @click="searchCity"
            class="px-3 py-1.5 rounded-sm text-xs font-serif-cn ink-seal cursor-pointer shrink-0"
          >
            寻城
          </button>
          <button
            type="button"
            @click="relocateByIp"
            :disabled="locating"
            class="px-2.5 py-1.5 rounded-sm text-xs font-serif-cn border cursor-pointer shrink-0 hover:border-[var(--celadon)] disabled:opacity-50"
            style="border-color: var(--line-strong); color: var(--ink-secondary);"
            title="按当前 IP 重新定位城市"
          >
            {{ locating ? '定位中…' : 'IP定位' }}
          </button>
        </div>

        <!-- 候选下拉 -->
        <div
          v-if="cityResults.length > 0"
          class="absolute right-0 left-0 mt-1 rounded-sm border shadow-xl z-20 max-h-56 overflow-y-auto"
          style="background: var(--bg-card-solid); border-color: var(--line-strong);"
        >
          <button
            v-for="c in cityResults"
            :key="c.id"
            type="button"
            @click="pickCity(c)"
            class="w-full px-3 py-2 text-left text-xs hover:bg-[var(--seal-red-soft)] flex items-center justify-between cursor-pointer"
          >
            <span class="font-serif-cn text-[var(--ink-primary)]">{{ c.name }}</span>
            <span class="text-[var(--ink-muted)]">{{ c.adm1 }} · {{ c.adm2 }}</span>
          </button>
        </div>
      </div>
    </header>

    <!-- 加载/异常提示 -->
    <div v-if="loading" class="grid grid-cols-1 md:grid-cols-3 gap-4">
      <div v-for="i in 3" :key="i" class="h-36 rounded-sm animate-pulse" style="background: var(--code-bg);" />
    </div>

    <div v-else-if="errorMsg" class="paper-card rounded-sm p-8 text-center space-y-2">
      <div class="font-serif-cn text-base text-[var(--seal-red)]">{{ errorMsg }}</div>
      <p class="text-xs text-[var(--ink-muted)]">请检查后端 `.env` 中和风天气配置是否正确。</p>
    </div>

    <template v-else-if="nowData">
      <!-- 灾害预警 -->
      <div
        v-for="w in warnings"
        :key="w.id"
        class="p-4 rounded-sm border flex items-start gap-3 text-xs"
        style="background: var(--seal-red-soft); border-color: var(--seal-red);"
      >
        <AlertTriangle class="w-4 h-4 text-[var(--seal-red)] shrink-0 mt-0.5" />
        <div class="space-y-1">
          <div class="font-serif-cn font-bold text-[var(--seal-red)]">{{ w.title }}</div>
          <p class="text-[var(--ink-secondary)] leading-relaxed">{{ w.text }}</p>
        </div>
      </div>

      <!-- 核心实况 + AI 天气提醒 + 日出日落 -->
      <section class="grid grid-cols-1 md:grid-cols-12 gap-5">
        <!-- 实况大卡（7列） -->
        <div class="md:col-span-7 paper-card rounded-sm p-6 flex flex-col justify-between gap-5">
          <div class="flex items-start justify-between">
            <div>
              <div class="flex items-baseline gap-3">
                <span class="font-mono-num text-5xl sm:text-6xl font-light text-[var(--ink-primary)]">
                  {{ nowData.temp }}°
                </span>
                <span class="font-serif-cn text-xl text-[var(--ink-secondary)]">{{ nowData.text }}</span>
              </div>
              <div class="mt-2 text-xs text-[var(--ink-muted)] font-mono-num">
                体感 {{ nowData.feelsLike }}°C · {{ nowData.windDir }} {{ nowData.windScale }}级 · 湿度 {{ nowData.humidity }}%
              </div>
            </div>
            <div class="text-right text-xs text-[var(--ink-muted)]">
              <div class="font-serif-cn text-[var(--celadon)]">实时观测</div>
              <div class="font-mono-num mt-1">气压 {{ nowData.pressure }} hPa</div>
              <div class="font-mono-num">能见度 {{ nowData.vis }} km</div>
            </div>
          </div>

          <!-- AI / 分钟级降水提醒 -->
          <div
            v-if="minutelySummary"
            class="p-3.5 rounded-sm border-l-2 text-sm font-serif-cn leading-relaxed"
            style="border-color: var(--celadon); background: var(--celadon-soft); color: var(--ink-primary);"
          >
            <span class="text-xs mr-2 px-1.5 py-0.5 rounded-[2px] ink-seal">
              {{ summarySource === 'ai' ? 'AI 嘱咐' : '降水简报' }}
            </span>
            {{ minutelySummary }}
          </div>
        </div>

        <!-- 日出日落与快捷城市（5列） -->
        <div class="md:col-span-5 paper-card rounded-sm p-6 flex flex-col justify-between gap-4">
          <div class="flex items-center justify-between pb-2.5 border-b text-xs font-serif-cn tracking-widest" style="border-color: var(--line-hair);">
            <span>日 月 升 落</span>
            <span class="font-mono-num text-[var(--ink-muted)]">{{ todayDate }}</span>
          </div>

          <div class="grid grid-cols-2 gap-4 py-2">
            <div class="space-y-1">
              <div class="text-xs text-[var(--ink-muted)] flex items-center gap-1.5 font-serif-cn">
                <Sunrise class="w-4 h-4 text-[var(--seal-red)]" />
                <span>日出</span>
              </div>
              <div class="font-mono-num text-xl font-semibold text-[var(--ink-primary)]">
                {{ formatClock(astronomy?.sunrise) }}
              </div>
            </div>
            <div class="space-y-1">
              <div class="text-xs text-[var(--ink-muted)] flex items-center gap-1.5 font-serif-cn">
                <Sunset class="w-4 h-4 text-[var(--celadon)]" />
                <span>日落</span>
              </div>
              <div class="font-mono-num text-xl font-semibold text-[var(--ink-primary)]">
                {{ formatClock(astronomy?.sunset) }}
              </div>
            </div>
          </div>

          <div class="pt-3 border-t flex flex-wrap items-center gap-1.5 text-xs" style="border-color: var(--line-hair);">
            <span class="text-[var(--ink-muted)] font-serif-cn mr-1">常用：</span>
            <button
              v-for="preset in presetCities"
              :key="preset.id"
              type="button"
              @click="pickCity(preset)"
              class="px-2 py-0.5 rounded-sm border cursor-pointer font-serif-cn transition hover:border-[var(--seal-red)]"
              :style="
                city.id === preset.id
                  ? 'border-color: var(--seal-red); color: var(--seal-red);'
                  : 'border-color: var(--line-hair); color: var(--ink-muted);'
              "
            >
              {{ preset.name }}
            </button>
          </div>
        </div>
      </section>

      <!-- 24 小时逐时预报 -->
      <section v-if="hourly.length > 0" class="paper-card rounded-sm p-5 space-y-4">
        <div class="flex items-center justify-between pb-2 border-b text-xs font-serif-cn tracking-widest" style="border-color: var(--line-hair);">
          <span class="font-semibold text-[var(--ink-primary)]">二 十 四 时 辰 气 候</span>
          <span class="text-[var(--ink-muted)] font-mono-num">24H HOURLY</span>
        </div>
        <div class="flex items-stretch gap-3 overflow-x-auto pb-2">
          <div
            v-for="h in hourly"
            :key="h.fxTime"
            class="shrink-0 w-20 p-3 rounded-sm border text-center space-y-1.5"
            style="border-color: var(--line-hair);"
          >
            <div class="font-mono-num text-xs text-[var(--ink-muted)]">{{ h.fxTime.slice(11, 16) }}</div>
            <div class="font-serif-cn text-xs text-[var(--celadon)] truncate">{{ h.text }}</div>
            <div class="font-mono-num text-base font-semibold text-[var(--ink-primary)]">{{ h.temp }}°</div>
            <div class="text-[11px] font-mono-num text-[var(--ink-faint)]">{{ h.pop ? `${h.pop}%雨` : `${h.windScale}级` }}</div>
          </div>
        </div>
      </section>

      <!-- 15 日预报 + 生活指数 -->
      <section class="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div class="lg:col-span-7 paper-card rounded-sm p-5 space-y-3">
          <div class="flex items-center justify-between pb-2 border-b text-xs font-serif-cn tracking-widest" style="border-color: var(--line-hair);">
            <span class="font-semibold text-[var(--ink-primary)]">近 日 晴 雨 推 演</span>
            <span class="text-[var(--ink-muted)] font-mono-num">{{ daily.length }} DAYS</span>
          </div>

          <div class="divide-y" style="border-color: var(--line-hair);">
            <div
              v-for="(d, idx) in daily.slice(0, 10)"
              :key="d.fxDate"
              class="py-2.5 flex items-center justify-between gap-3 text-xs"
              style="border-color: var(--line-hair);"
            >
              <span class="font-mono-num w-20 text-[var(--ink-secondary)]">
                {{ idx === 0 ? '今日' : d.fxDate.slice(5) }}
              </span>
              <span class="font-serif-cn flex-1 text-[var(--ink-primary)]">
                {{ d.textDay }}{{ d.textNight && d.textNight !== d.textDay ? ` 转 ${d.textNight}` : '' }}
              </span>
              <span class="font-mono-num text-[var(--ink-muted)] w-16 text-right">湿 {{ d.humidity }}%</span>
              <span class="font-mono-num w-24 text-right font-semibold text-[var(--ink-primary)]">
                <span class="text-[var(--celadon)]">{{ d.tempMin }}°</span>
                <span class="mx-1 opacity-40">/</span>
                <span class="text-[var(--seal-red)]">{{ d.tempMax }}°</span>
              </span>
            </div>
          </div>
        </div>

        <div class="lg:col-span-5 paper-card rounded-sm p-5 space-y-3">
          <div class="flex items-center justify-between pb-2 border-b text-xs font-serif-cn tracking-widest" style="border-color: var(--line-hair);">
            <span class="font-semibold text-[var(--ink-primary)]">起 居 宜 适</span>
            <span class="text-[var(--ink-muted)] font-mono-num">INDICES</span>
          </div>
          <div class="space-y-3">
            <div
              v-for="idx in indices"
              :key="idx.type"
              class="p-3 rounded-sm border space-y-1"
              style="border-color: var(--line-hair);"
            >
              <div class="flex items-center justify-between text-xs">
                <span class="font-serif-cn font-semibold text-[var(--ink-primary)]">{{ idx.name }}</span>
                <span class="px-2 py-0.5 rounded-[2px] text-[11px]" style="background: var(--celadon-soft); color: var(--celadon);">
                  {{ idx.category }}
                </span>
              </div>
              <p class="text-xs text-[var(--ink-muted)] leading-relaxed">{{ idx.text }}</p>
            </div>
          </div>
        </div>
      </section>
    </template>
  </main>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { AlertTriangle, Search, Sunrise, Sunset } from 'lucide-vue-next'
import { api } from '@/api'
import { formatDateISO } from '@/utils/lunar'
import {
  DEFAULT_FALLBACK_CITY,
  getMinutelyLocationParam,
  locateCityByIp,
  resolveDefaultCity,
  saveSelectedCity,
  type WeatherCity,
} from '@/utils/weatherCity'

const presetCities: WeatherCity[] = [
  DEFAULT_FALLBACK_CITY,
  { id: '101180101', name: '郑州', lon: '113.66', lat: '34.75' },
  { id: '101010100', name: '北京', lon: '116.41', lat: '39.90' },
  { id: '101020100', name: '上海', lon: '121.47', lat: '31.23' },
  { id: '101210101', name: '杭州', lon: '120.15', lat: '30.28' },
  { id: '101280601', name: '深圳', lon: '114.05', lat: '22.54' },
]

const todayDate = formatDateISO(new Date())
const city = ref<WeatherCity>(DEFAULT_FALLBACK_CITY)
const cityQuery = ref('')
const cityResults = ref<WeatherCity[]>([])
const locating = ref(false)

const loading = ref(true)
const errorMsg = ref('')
const nowData = ref<any>(null)
const daily = ref<any[]>([])
const hourly = ref<any[]>([])
const warnings = ref<any[]>([])
const astronomy = ref<any>(null)
const indices = ref<any[]>([])
const minutelySummary = ref('')
const summarySource = ref('')

function formatClock(iso?: string) {
  if (!iso) return '--:--'
  const idx = iso.indexOf('T')
  return idx >= 0 ? iso.slice(idx + 1, idx + 6) : iso.slice(0, 5)
}

async function loadWeather() {
  loading.value = true
  errorMsg.value = ''
  const loc = city.value.id
  const minutelyLoc = getMinutelyLocationParam(city.value)
  try {
    const mainRes = await api.weatherNow(loc)
    nowData.value = mainRes.data?.now || null
    daily.value = mainRes.data?.daily || []

    const [hRes, mRes, wRes, aRes, iRes] = await Promise.allSettled([
      api.weatherHourly(loc),
      api.weatherMinutely(minutelyLoc),
      api.weatherWarnings(loc),
      api.weatherAstronomy(loc, todayDate),
      api.weatherIndices(loc),
    ])
    hourly.value = hRes.status === 'fulfilled' ? hRes.value.data?.hourly || [] : []
    if (mRes.status === 'fulfilled') {
      minutelySummary.value = mRes.value.data?.summary || ''
      summarySource.value = mRes.value.data?.summarySource || ''
    } else {
      minutelySummary.value = ''
    }
    warnings.value = wRes.status === 'fulfilled' ? wRes.value.data?.warnings || [] : []
    astronomy.value = aRes.status === 'fulfilled' ? aRes.value.data || null : null
    indices.value = iRes.status === 'fulfilled' ? iRes.value.data?.indices || [] : []
  } catch (err: any) {
    errorMsg.value = err.message || '获取天气信息失败'
    nowData.value = null
  } finally {
    loading.value = false
  }
}

async function searchCity() {
  const q = cityQuery.value.trim()
  if (!q) return
  try {
    const res = await api.weatherSearchCity(q)
    cityResults.value = res.data || []
  } catch {
    cityResults.value = []
  }
}

function pickCity(c: WeatherCity) {
  city.value = { id: c.id, name: c.name, adm1: c.adm1, adm2: c.adm2, lon: c.lon, lat: c.lat }
  saveSelectedCity(city.value)
  cityResults.value = []
  cityQuery.value = ''
  loadWeather()
}

async function relocateByIp() {
  locating.value = true
  try {
    city.value = await locateCityByIp(true)
    await loadWeather()
  } finally {
    locating.value = false
  }
}

onMounted(async () => {
  city.value = await resolveDefaultCity()
  await loadWeather()
})
</script>
