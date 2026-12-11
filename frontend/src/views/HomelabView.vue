<template>
  <main class="max-w-6xl mx-auto px-4 sm:px-6 pt-8 pb-14 space-y-8 ink-enter">
    <!-- 未登录提示 -->
    <section v-if="!authed" class="max-w-md mx-auto mt-10 paper-card rounded-sm p-8 text-center space-y-4">
      <div class="inline-flex w-10 h-10 rounded-[4px] items-center justify-center font-serif-cn font-bold text-sm ink-seal">
        器物
      </div>
      <h1 class="font-serif-cn text-2xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
        私 房 器 物 架
      </h1>
      <p class="text-xs text-[var(--ink-muted)] font-serif-cn leading-relaxed">
        本页收纳私人 Homelab 自建服务与宿主机实时探针，仅管理员登录后可见。
      </p>
      <router-link to="/admin" class="inline-block px-5 py-2 rounded-sm text-xs font-serif-cn ink-seal">
        前往笔墨台验证口令 →
      </router-link>
    </section>

    <template v-else>
      <!-- 顶部栏 -->
      <header class="pb-5 border-b-2 flex flex-wrap items-end justify-between gap-4" style="border-color: var(--ink-primary);">
        <div>
          <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1">
            HOMELAB SHELF & TELEMETRY
          </div>
          <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
            器 物 架
          </h1>
        </div>

        <div class="flex items-center gap-2 text-xs">
          <button
            type="button"
            @click="refreshAll"
            :disabled="probing"
            class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--celadon)] disabled:opacity-50"
            style="border-color: var(--line-strong); color: var(--ink-secondary);"
          >
            {{ probing ? '探活中…' : '刷新探针 & 测活' }}
          </button>
          <button
            type="button"
            @click="openCreate"
            class="px-3.5 py-1.5 rounded-sm font-serif-cn ink-seal cursor-pointer"
          >
            + 添置器物
          </button>
        </div>
      </header>

      <!-- 宿主机轻量探针 -->
      <section v-if="stats" class="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <div class="paper-card rounded-sm p-4 space-y-1.5">
          <div class="text-xs font-serif-cn text-[var(--ink-muted)]">宿主机</div>
          <div class="font-mono-num text-sm font-semibold text-[var(--ink-primary)] truncate">{{ stats.hostname }}</div>
          <div class="text-[11px] font-mono-num text-[var(--ink-muted)]">
            运行 {{ formatUptime(stats.uptime_seconds) }}
          </div>
        </div>

        <div class="paper-card rounded-sm p-4 space-y-1.5">
          <div class="text-xs font-serif-cn text-[var(--ink-muted)]">CPU 负载 ({{ stats.cpu_cores }} 核)</div>
          <div class="font-mono-num text-lg font-semibold text-[var(--ink-primary)]">
            {{ stats.load_avg[0]?.toFixed(2) }}
          </div>
          <div class="text-[11px] font-mono-num text-[var(--ink-muted)]">
            5m {{ stats.load_avg[1]?.toFixed(2) }} · 15m {{ stats.load_avg[2]?.toFixed(2) }}
          </div>
        </div>

        <div class="paper-card rounded-sm p-4 space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="font-serif-cn text-[var(--ink-muted)]">内存水位</span>
            <span class="font-mono-num font-semibold" :style="{ color: stats.memory.percent > 80 ? 'var(--seal-red)' : 'var(--celadon)' }">
              {{ stats.memory.percent }}%
            </span>
          </div>
          <div class="h-1.5 rounded-full overflow-hidden" style="background: var(--line-hair);">
            <div
              class="h-full rounded-full transition-all"
              :style="{
                width: `${stats.memory.percent}%`,
                background: stats.memory.percent > 80 ? 'var(--seal-red)' : 'var(--celadon)',
              }"
            />
          </div>
          <div class="text-[11px] font-mono-num text-[var(--ink-muted)]">
            {{ stats.memory.used_mb }} / {{ stats.memory.total_mb }} MB
          </div>
        </div>

        <div class="paper-card rounded-sm p-4 space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="font-serif-cn text-[var(--ink-muted)]">系统磁盘</span>
            <span class="font-mono-num font-semibold text-[var(--ink-primary)]">{{ stats.disk.percent }}%</span>
          </div>
          <div class="h-1.5 rounded-full overflow-hidden" style="background: var(--line-hair);">
            <div
              class="h-full rounded-full transition-all"
              :style="{ width: `${stats.disk.percent}%`, background: 'var(--seal-red)' }"
            />
          </div>
          <div class="text-[11px] font-mono-num text-[var(--ink-muted)]">
            已用 {{ stats.disk.used_gb }}G · 剩余 {{ stats.disk.free_gb }}G
          </div>
        </div>
      </section>

      <!-- 按分组展示服务卡片 -->
      <section v-if="groupedServices.length === 0" class="paper-card rounded-sm p-10 text-center text-xs font-serif-cn text-[var(--ink-muted)]">
        器物架空空如也，点右上角「+ 添置器物」收纳你的自建服务吧。
      </section>

      <section v-for="group in groupedServices" :key="group.name" class="space-y-3">
        <div class="flex items-center gap-3">
          <h2 class="font-serif-cn text-base font-bold tracking-widest text-[var(--ink-primary)]">
            {{ group.name }}
          </h2>
          <span class="h-px flex-1" style="background: var(--line-hair);" />
          <span class="text-xs font-mono-num text-[var(--ink-muted)]">{{ group.items.length }}</span>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div
            v-for="svc in group.items"
            :key="svc.id"
            class="paper-card paper-card-hover rounded-sm p-4 flex flex-col justify-between gap-3 group"
          >
            <div class="flex items-start justify-between gap-3">
              <a
                :href="svc.url"
                target="_blank"
                rel="noopener noreferrer"
                class="flex items-start gap-3 min-w-0 flex-1"
              >
                <span
                  class="w-9 h-9 rounded-[3px] flex items-center justify-center font-serif-cn font-bold text-xs shrink-0 ink-seal"
                >
                  {{ svc.badge || '器' }}
                </span>
                <div class="min-w-0">
                  <div class="font-serif-cn font-bold text-sm text-[var(--ink-primary)] group-hover:text-[var(--seal-red)] transition truncate">
                    {{ svc.name }}
                  </div>
                  <div class="text-xs font-mono-num text-[var(--ink-muted)] truncate mt-0.5">
                    {{ cleanHost(svc.url) }}
                  </div>
                </div>
              </a>

              <!-- 在线状态小圆点 -->
              <div class="flex items-center gap-1.5 text-[11px] font-mono-num shrink-0 pt-0.5">
                <template v-if="pings[String(svc.id)]">
                  <span
                    class="w-2 h-2 rounded-full"
                    :style="{
                      background: pings[String(svc.id)].online ? '#22c55e' : 'var(--seal-red)',
                      boxShadow: pings[String(svc.id)].online ? '0 0 6px rgba(34,197,94,0.6)' : 'none',
                    }"
                  />
                  <span class="text-[var(--ink-muted)]">
                    {{ pings[String(svc.id)].online ? `${pings[String(svc.id)].latency_ms}ms` : '离线' }}
                  </span>
                </template>
                <span v-else class="w-2 h-2 rounded-full opacity-30 bg-current" />
              </div>
            </div>

            <p v-if="svc.description" class="text-xs text-[var(--ink-secondary)] leading-relaxed line-clamp-2">
              {{ svc.description }}
            </p>

            <div class="flex items-center justify-between pt-2 border-t text-xs" style="border-color: var(--line-hair);">
              <a
                :href="svc.url"
                target="_blank"
                rel="noopener noreferrer"
                class="font-serif-cn text-[var(--celadon)] hover:underline"
              >
                直达服务 ↗
              </a>
              <div class="flex items-center gap-2.5 text-[var(--ink-muted)]">
                <button type="button" @click="openEdit(svc)" class="hover:text-[var(--ink-primary)] cursor-pointer">编辑</button>
                <button type="button" @click="removeSvc(svc)" class="text-[var(--seal-red)] hover:underline cursor-pointer">删除</button>
              </div>
            </div>
          </div>
        </div>
      </section>
    </template>

    <!-- 添加 / 编辑器物弹窗 -->
    <Teleport to="body">
      <div
        v-if="modalOpen"
        class="fixed inset-0 z-50 flex items-center justify-center p-4"
        style="background: rgba(12, 11, 9, 0.62); backdrop-filter: blur(4px);"
        @click.self="modalOpen = false"
      >
        <form
          @submit.prevent="saveSvc"
          class="w-full max-w-md rounded-sm border shadow-2xl p-6 space-y-3.5 text-xs"
          style="background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);"
        >
          <div class="flex items-center justify-between pb-2.5 border-b" style="border-color: var(--line-hair);">
            <span class="font-serif-cn font-bold text-base">{{ form.id ? '编辑器物' : '添置新器物' }}</span>
            <button type="button" @click="modalOpen = false" class="cursor-pointer text-[var(--ink-muted)]">关闭</button>
          </div>

          <div class="grid grid-cols-4 gap-2.5">
            <input
              v-model="form.badge"
              type="text"
              maxlength="2"
              placeholder="印字"
              class="px-2.5 py-2 rounded-sm border bg-transparent text-center font-serif-cn"
              style="border-color: var(--line-hair);"
            />
            <input
              v-model="form.name"
              type="text"
              required
              placeholder="服务名称（如：AstrBot 控制台）"
              class="col-span-3 px-3 py-2 rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
              style="border-color: var(--line-strong);"
            />
          </div>

          <input
            v-model="form.url"
            type="url"
            required
            placeholder="访问地址（如：https://bot.gxd99999.cn）"
            class="w-full px-3 py-2 rounded-sm border bg-transparent font-mono-num outline-none focus:border-[var(--seal-red)]"
            style="border-color: var(--line-hair);"
          />

          <div class="grid grid-cols-2 gap-2.5">
            <input
              v-model="form.group_name"
              type="text"
              placeholder="分组（如：云端服务 / 家庭主机）"
              class="px-3 py-1.5 rounded-sm border bg-transparent outline-none"
              style="border-color: var(--line-hair);"
            />
            <input
              v-model.number="form.sort_order"
              type="number"
              placeholder="排序值"
              class="px-3 py-1.5 rounded-sm border bg-transparent font-mono-num outline-none"
              style="border-color: var(--line-hair);"
            />
          </div>

          <input
            v-model="form.check_url"
            type="text"
            placeholder="独立测活地址（留空则直接测访问地址）"
            class="w-full px-3 py-1.5 rounded-sm border bg-transparent font-mono-num outline-none"
            style="border-color: var(--line-hair);"
          />

          <input
            v-model="form.description"
            type="text"
            placeholder="简短说明（可选）"
            class="w-full px-3 py-1.5 rounded-sm border bg-transparent outline-none"
            style="border-color: var(--line-hair);"
          />

          <button type="submit" class="w-full py-2.5 rounded-sm font-serif-cn text-sm ink-seal cursor-pointer">
            保存至器物架
          </button>
        </form>
      </div>
    </Teleport>
  </main>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import {
  api,
  type HomelabPingResult,
  type HomelabServiceItem,
  type HomelabStats,
} from '@/api'

const authed = ref(false)
const probing = ref(false)
const stats = ref<HomelabStats | null>(null)
const services = ref<HomelabServiceItem[]>([])
const pings = ref<Record<string, HomelabPingResult>>({})

const modalOpen = ref(false)
const form = reactive({
  id: null as number | null,
  name: '',
  url: '',
  group_name: '云端自建',
  description: '',
  badge: '器',
  check_url: '',
  sort_order: 0,
})

const groupedServices = computed(() => {
  const map = new Map<string, HomelabServiceItem[]>()
  for (const s of services.value) {
    const g = s.group_name || '自建服务'
    if (!map.has(g)) map.set(g, [])
    map.get(g)!.push(s)
  }
  return Array.from(map.entries()).map(([name, items]) => ({ name, items }))
})

function cleanHost(u: string) {
  return u.replace(/^https?:\/\//, '').replace(/\/$/, '')
}

function formatUptime(sec: number) {
  if (!sec) return '—'
  const days = Math.floor(sec / 86400)
  const hrs = Math.floor((sec % 86400) / 3600)
  const mins = Math.floor((sec % 3600) / 60)
  if (days > 0) return `${days} 天 ${hrs} 小时`
  return `${hrs} 小时 ${mins} 分`
}

async function refreshAll() {
  probing.value = true
  try {
    const [st, svcs] = await Promise.all([api.homelabStats(), api.homelabServices()])
    stats.value = st
    services.value = svcs
    pings.value = await api.homelabPing()
  } finally {
    probing.value = false
  }
}

function openCreate() {
  Object.assign(form, {
    id: null,
    name: '',
    url: 'https://',
    group_name: '云端自建',
    description: '',
    badge: '器',
    check_url: '',
    sort_order: services.value.length + 1,
  })
  modalOpen.value = true
}

function openEdit(svc: HomelabServiceItem) {
  Object.assign(form, { ...svc })
  modalOpen.value = true
}

async function saveSvc() {
  const payload = {
    name: form.name,
    url: form.url,
    group_name: form.group_name,
    description: form.description,
    badge: form.badge,
    check_url: form.check_url,
    sort_order: form.sort_order,
  }
  if (form.id) {
    await api.homelabUpdateService(form.id, payload)
  } else {
    await api.homelabCreateService(payload)
  }
  modalOpen.value = false
  await refreshAll()
}

async function removeSvc(svc: HomelabServiceItem) {
  if (!window.confirm(`确认移除「${svc.name}」？`)) return
  await api.homelabDeleteService(svc.id)
  await refreshAll()
}

onMounted(async () => {
  try {
    const me = await api.authMe()
    authed.value = me.authenticated
    if (authed.value) await refreshAll()
  } catch {
    authed.value = false
  }
})
</script>
