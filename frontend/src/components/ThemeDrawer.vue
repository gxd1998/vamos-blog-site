<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div
        v-if="open"
        class="fixed inset-0 z-50 flex justify-end"
        style="background: rgba(12, 11, 9, 0.48); backdrop-filter: blur(4px);"
        @click.self="$emit('close')"
      >
        <aside
          class="w-full max-w-sm h-full flex flex-col border-l shadow-2xl overflow-hidden"
          style="background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);"
        >
          <!-- 抽屉头 -->
          <div
            class="px-5 py-4 border-b flex items-center justify-between"
            style="border-color: var(--line-hair);"
          >
            <div>
              <div class="font-serif-cn text-lg font-bold tracking-[0.2em] text-[var(--ink-primary)]">
                四 时 画 卷
              </div>
              <div class="text-xs text-[var(--ink-muted)] mt-0.5">
                择一境入画 · 全站实时换装
              </div>
            </div>
            <button
              type="button"
              @click="$emit('close')"
              class="p-1.5 rounded-sm border text-[var(--ink-muted)] hover:text-[var(--ink-primary)] cursor-pointer"
              style="border-color: var(--line-hair);"
              aria-label="关闭画卷抽屉"
            >
              <X class="w-4 h-4" />
            </button>
          </div>

          <!-- 主内容区 -->
          <div class="flex-1 overflow-y-auto p-5 space-y-6">
            <!-- 顺应四时开关 -->
            <div
              class="p-3.5 rounded-sm border flex items-center justify-between gap-3 text-xs"
              style="border-color: var(--line-hair); background: var(--celadon-soft);"
            >
              <div>
                <div class="font-serif-cn font-semibold text-[var(--ink-primary)]">
                  顺应四时（按节气自动）
                </div>
                <div class="text-[11px] text-[var(--ink-muted)] mt-0.5">
                  当季推荐：{{ recommendedName }}
                </div>
              </div>
              <input
                type="checkbox"
                :checked="autoSeason"
                @change="setAutoSeason(($event.target as HTMLInputElement).checked)"
                class="w-4 h-4 accent-[var(--seal-red)] cursor-pointer"
              />
            </div>

            <!-- 内置五境四时画卷 -->
            <div class="space-y-2.5">
              <div class="text-xs font-serif-cn tracking-widest text-[var(--ink-muted)]">
                内置五境
              </div>
              <div class="grid grid-cols-2 gap-2.5">
                <button
                  v-for="t in BUILTIN_THEMES"
                  :key="t.key"
                  type="button"
                  @click="selectTheme(t.key, true)"
                  class="p-3 rounded-sm border text-left transition cursor-pointer space-y-2"
                  :style="
                    activeThemeKey === t.key
                      ? `border-color: ${t.accent}; background: ${t.accentSoft};`
                      : 'border-color: var(--line-hair);'
                  "
                >
                  <div class="flex items-center justify-between">
                    <span
                      class="w-4 h-4 rounded-full border"
                      :style="{ background: t.bg, borderColor: t.lineStrong }"
                    />
                    <span class="flex items-center gap-1">
                      <span class="w-2.5 h-2.5 rounded-full" :style="{ background: t.accent }" />
                      <span class="w-2.5 h-2.5 rounded-full" :style="{ background: t.sub }" />
                    </span>
                  </div>
                  <div
                    class="font-serif-cn text-xs font-semibold truncate"
                    :style="{ color: activeThemeKey === t.key ? t.accent : 'var(--ink-primary)' }"
                  >
                    {{ t.name }}
                  </div>
                  <div class="text-[11px] text-[var(--ink-muted)] truncate">
                    {{ t.seasonTag }} · {{ t.mode === 'dark' ? '夜境' : '昼境' }}
                  </div>
                </button>
              </div>
            </div>

            <!-- 自定义画卷 -->
            <div class="space-y-2.5">
              <div class="flex items-center justify-between">
                <span class="text-xs font-serif-cn tracking-widest text-[var(--ink-muted)]">
                  自定义画卷 ({{ customThemes.length }})
                </span>
                <button
                  v-if="isAdmin"
                  type="button"
                  @click="toggleForm()"
                  class="text-xs font-serif-cn text-[var(--seal-red)] hover:underline cursor-pointer"
                >
                  {{ formOpen ? '收起表单' : '+ 自创画卷' }}
                </button>
              </div>

              <div v-if="customThemes.length > 0" class="grid grid-cols-2 gap-2.5">
                <div
                  v-for="ct in customThemes"
                  :key="ct.key"
                  @click="selectTheme(ct.key, true)"
                  class="p-3 rounded-sm border text-left transition cursor-pointer space-y-1.5 relative group"
                  :style="
                    activeThemeKey === ct.key
                      ? `border-color: ${ct.accent}; background: ${ct.accentSoft};`
                      : 'border-color: var(--line-hair);'
                  "
                >
                  <div class="flex items-center justify-between">
                    <span
                      class="w-4 h-4 rounded-full border"
                      :style="{ background: ct.bg, borderColor: ct.lineStrong }"
                    />
                    <div class="flex items-center gap-1">
                      <span class="w-2.5 h-2.5 rounded-full" :style="{ background: ct.accent }" />
                      <button
                        v-if="isAdmin && ct.customId"
                        type="button"
                        @click.stop="removeCustom(ct.customId, ct.name)"
                        class="text-xs text-[var(--seal-red)] ml-1 opacity-75 hover:opacity-100 cursor-pointer"
                        title="删除画卷"
                      >
                        ×
                      </button>
                    </div>
                  </div>
                  <div
                    class="font-serif-cn text-xs font-semibold truncate"
                    :style="{ color: activeThemeKey === ct.key ? ct.accent : 'var(--ink-primary)' }"
                  >
                    {{ ct.name }}
                  </div>
                  <div class="text-[11px] text-[var(--ink-muted)] truncate">
                    {{ ct.playlistName ? `♪ ${ct.playlistName}` : (ct.wallpaperUrl ? '含壁纸' : '纯色境') }}
                  </div>
                </div>
              </div>

              <div
                v-else-if="!formOpen"
                class="p-3.5 rounded-sm border border-dashed text-xs text-[var(--ink-muted)] font-serif-cn text-center"
                style="border-color: var(--line-hair);"
              >
                {{ isAdmin ? '尚未创建自定义画卷，点右上角「+ 自创画卷」上传壁纸与配色' : '登录笔墨台后可自创壁纸画卷与绑定歌单' }}
              </div>

              <!-- 管理员自创画卷表单 -->
              <form
                v-if="isAdmin && formOpen"
                @submit.prevent="submitCustomTheme"
                class="p-4 rounded-sm border space-y-3 text-xs"
                style="border-color: var(--line-strong); background: var(--bg-card);"
              >
                <div class="font-serif-cn font-bold text-[var(--ink-primary)]">新建自定义画卷</div>
                <input
                  v-model="form.name"
                  type="text"
                  required
                  placeholder="画卷名称（如：黑神话鎏金）"
                  class="w-full px-2.5 py-1.5 rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
                  style="border-color: var(--line-hair);"
                />
                <div class="grid grid-cols-2 gap-2">
                  <select
                    v-model="form.mode"
                    class="px-2 py-1.5 rounded-sm border bg-transparent"
                    style="border-color: var(--line-hair);"
                  >
                    <option value="dark">暗境底色</option>
                    <option value="light">浅境底色</option>
                  </select>
                  <select
                    v-model="form.fx_type"
                    class="px-2 py-1.5 rounded-sm border bg-transparent"
                    style="border-color: var(--line-hair);"
                  >
                    <option value="none">无微动效</option>
                    <option value="glow">微萤光点</option>
                    <option value="snow">轻柔飘雪</option>
                    <option value="rain">斜风细雨</option>
                    <option value="leaf">落叶飘零</option>
                  </select>
                </div>

                <div class="grid grid-cols-3 gap-2">
                  <label class="space-y-1">
                    <span class="block text-[11px] text-[var(--ink-muted)]">纸底色</span>
                    <input v-model="form.bg_color" type="color" class="w-full h-7 rounded cursor-pointer bg-transparent" />
                  </label>
                  <label class="space-y-1">
                    <span class="block text-[11px] text-[var(--ink-muted)]">印章主色</span>
                    <input v-model="form.accent_color" type="color" class="w-full h-7 rounded cursor-pointer bg-transparent" />
                  </label>
                  <label class="space-y-1">
                    <span class="block text-[11px] text-[var(--ink-muted)]">青黛辅色</span>
                    <input v-model="form.sub_color" type="color" class="w-full h-7 rounded cursor-pointer bg-transparent" />
                  </label>
                </div>

                <div class="space-y-1">
                  <label class="block text-[11px] text-[var(--ink-muted)]">背景壁纸（可选，自动压缩为 WebP）</label>
                  <input
                    type="file"
                    accept="image/*"
                    @change="onPickWallpaper"
                    class="w-full text-[11px]"
                  />
                </div>

                <div class="space-y-1">
                  <div class="flex justify-between text-[11px] text-[var(--ink-muted)]">
                    <span>壁纸墨韵透明度</span>
                    <span class="font-mono-num">{{ Math.round(form.wallpaper_opacity * 100) }}%</span>
                  </div>
                  <input
                    v-model.number="form.wallpaper_opacity"
                    type="range"
                    min="0.06"
                    max="0.55"
                    step="0.02"
                    class="w-full accent-[var(--seal-red)]"
                  />
                </div>

                <select
                  v-model="form.playlist_id"
                  class="w-full px-2 py-1.5 rounded-sm border bg-transparent"
                  style="border-color: var(--line-hair);"
                >
                  <option :value="null">不关联歌单</option>
                  <option v-for="pl in playlists" :key="pl.id" :value="pl.id">绑定歌单：{{ pl.name }}</option>
                </select>

                <button
                  type="submit"
                  :disabled="saving"
                  class="w-full py-2 rounded-sm font-serif-cn ink-seal cursor-pointer disabled:opacity-50"
                >
                  {{ saving ? '保存中…' : '保存并启用此画卷' }}
                </button>
              </form>
            </div>
          </div>

          <!-- 底部微动效开关 -->
          <div
            class="px-5 py-3.5 border-t flex items-center justify-between text-xs"
            style="border-color: var(--line-hair); color: var(--ink-muted);"
          >
            <span class="font-serif-cn">氛围微动效（雪 / 雨 / 落叶）</span>
            <button
              type="button"
              @click="toggleFx()"
              class="px-3 py-1 rounded-sm border cursor-pointer font-serif-cn"
              style="border-color: var(--line-strong); color: var(--ink-primary);"
            >
              {{ fxEnabled ? '已开启' : '已关闭' }}
            </button>
          </div>
        </aside>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { X } from 'lucide-vue-next'
import { api, type MusicPlaylist } from '@/api'
import {
  BUILTIN_THEMES,
  activeThemeKey,
  autoSeason,
  customThemes,
  fxEnabled,
  getSeasonKeyByDate,
  loadCustomThemes,
  selectTheme,
  setAutoSeason,
  toggleFx,
} from '@/utils/theme'

const props = defineProps<{ open: boolean }>()
defineEmits<{ (e: 'close'): void }>()

const isAdmin = ref(false)
const formOpen = ref(false)
const saving = ref(false)
const playlists = ref<MusicPlaylist[]>([])
const wallpaperFile = ref<File | null>(null)

const form = reactive({
  name: '',
  mode: 'dark' as 'light' | 'dark',
  bg_color: '#0e0d0b',
  accent_color: '#c9a259',
  sub_color: '#6ca89b',
  wallpaper_opacity: 0.22,
  fx_type: 'glow' as 'none' | 'snow' | 'rain' | 'leaf' | 'glow',
  playlist_id: null as number | null,
})

const recommendedName = computed(() => {
  const k = getSeasonKeyByDate()
  return BUILTIN_THEMES.find((t) => t.key === k)?.name || '秋 · 霜林飞鸿'
})

function toggleForm() {
  formOpen.value = !formOpen.value
  if (formOpen.value && playlists.value.length === 0) {
    api.musicPlaylists().then((list) => (playlists.value = list)).catch(() => {})
  }
}

function onPickWallpaper(e: Event) {
  const input = e.target as HTMLInputElement
  wallpaperFile.value = input.files?.[0] || null
}

async function submitCustomTheme() {
  if (!form.name.trim()) return
  saving.value = true
  try {
    const fd = new FormData()
    fd.append('name', form.name.trim())
    fd.append('mode', form.mode)
    fd.append('bg_color', form.bg_color)
    fd.append('accent_color', form.accent_color)
    fd.append('sub_color', form.sub_color)
    fd.append('wallpaper_opacity', String(form.wallpaper_opacity))
    fd.append('fx_type', form.fx_type)
    if (form.playlist_id !== null) fd.append('playlist_id', String(form.playlist_id))
    if (wallpaperFile.value) fd.append('wallpaper', wallpaperFile.value)

    const created = await api.adminCreateTheme(fd)
    await loadCustomThemes()
    selectTheme(`custom:${created.id}`, true)
    form.name = ''
    wallpaperFile.value = null
    formOpen.value = false
  } finally {
    saving.value = false
  }
}

async function removeCustom(id: number, name: string) {
  if (!window.confirm(`确认删除自定义画卷「${name}」？`)) return
  await api.adminDeleteTheme(id)
  await loadCustomThemes()
  if (activeThemeKey.value === `custom:${id}`) {
    selectTheme(getSeasonKeyByDate(), false)
  }
}

watch(
  () => props.open,
  (val) => {
    if (val) {
      api.authMe().then((r) => (isAdmin.value = r.authenticated)).catch(() => {})
      loadCustomThemes()
    }
  }
)
</script>

<style scoped>
.drawer-fade-enter-active,
.drawer-fade-leave-active {
  transition: opacity 0.24s ease;
}
.drawer-fade-enter-from,
.drawer-fade-leave-to {
  opacity: 0;
}
</style>
