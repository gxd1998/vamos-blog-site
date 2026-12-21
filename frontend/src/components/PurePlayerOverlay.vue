<template>
  <Teleport to="body">
    <Transition name="pure-fade">
      <div
        v-if="state.pureOpen && state.currentTrack"
        class="fixed inset-0 z-50 flex flex-col overflow-hidden select-none text-[#f3eee5]"
        style="background: #0d0e11;"
      >
        <!-- 动态氛围背景：封面极柔光晕 / 水墨天青鎏金氛围 -->
        <div class="absolute inset-0 pointer-events-none overflow-hidden">
          <img
            v-if="state.currentTrack.cover_url"
            :src="state.currentTrack.cover_url"
            alt=""
            class="w-full h-full object-cover scale-125 blur-[72px] opacity-30 transition-all duration-1000"
          />
          <div
            v-else
            class="w-full h-full pure-ambient-mesh"
          />
          <div
            class="absolute inset-0"
            style="background: radial-gradient(circle at 50% 35%, rgba(18, 22, 28, 0.35), rgba(9, 10, 14, 0.92) 82%);"
          />
        </div>

        <!-- 顶部导航栏 -->
        <header class="relative z-20 px-4 sm:px-8 pt-4 pb-3 flex items-center justify-between gap-3">
          <!-- 左：曲名与歌手 -->
          <div class="min-w-0 flex items-center gap-3 flex-1">
            <div
              class="w-10 h-10 rounded-full overflow-hidden shrink-0 border border-white/15 flex items-center justify-center vinyl-rotating"
              :class="{ 'vinyl-paused': !state.isPlaying }"
              style="background: linear-gradient(135deg, #27444c, #3d2c28);"
            >
              <img
                v-if="state.currentTrack.cover_url"
                :src="state.currentTrack.cover_url"
                :alt="state.currentTrack.title"
                class="w-full h-full object-cover"
              />
              <span v-else class="font-serif-cn text-xs font-bold text-[#ece4d6]">
                {{ state.currentTrack.title.slice(0, 2) }}
              </span>
            </div>
            <div class="min-w-0">
              <div class="font-serif-cn text-sm sm:text-base font-bold tracking-wide truncate text-[#f8f3ea]">
                {{ state.currentTrack.title }}
              </div>
              <div class="text-xs text-white/55 truncate">
                {{ state.currentTrack.artist }}<span v-if="state.currentTrack.album"> · {{ state.currentTrack.album }}</span>
              </div>
            </div>
          </div>

          <!-- 中：歌词 / MV 模式切换 -->
          <div class="flex items-center gap-1 p-1 rounded-full border border-white/12 bg-white/6 backdrop-blur-md shrink-0">
            <button
              type="button"
              @click="switchTab('lyric')"
              class="px-3.5 py-1 rounded-full text-xs font-serif-cn tracking-wider transition cursor-pointer"
              :class="
                state.pureTab === 'lyric'
                  ? 'bg-[#c44536] text-[#faf6ef] font-semibold shadow'
                  : 'text-white/65 hover:text-white'
              "
            >
              词 · 歌词
            </button>
            <button
              v-if="hasMv"
              type="button"
              @click="switchTab('mv')"
              class="px-3.5 py-1 rounded-full text-xs font-serif-cn tracking-wider transition cursor-pointer flex items-center gap-1"
              :class="
                state.pureTab === 'mv'
                  ? 'bg-[#c44536] text-[#faf6ef] font-semibold shadow'
                  : 'text-white/65 hover:text-white'
              "
            >
              <Film class="w-3.5 h-3.5" />
              影 · MV
            </button>
            <button
              v-else-if="isAdmin"
              type="button"
              @click="openMvBindModal"
              class="px-3 py-1 rounded-full text-xs font-serif-cn text-white/55 hover:text-[#e5b567] transition cursor-pointer"
              title="为当前曲目关联 MV 视频"
            >
              + 绑定 MV
            </button>
          </div>

          <!-- 右：曲单抽屉 + 退出 -->
          <div class="flex items-center justify-end gap-2 flex-1">
            <button
              type="button"
              @click="drawerOpen = !drawerOpen"
              class="px-3 py-1.5 rounded-full text-xs font-serif-cn border border-white/15 bg-white/6 hover:bg-white/12 text-white/80 cursor-pointer flex items-center gap-1.5"
              title="曲目列表"
            >
              <ListMusic class="w-3.5 h-3.5" />
              <span class="hidden sm:inline">曲单</span>
            </button>
            <button
              type="button"
              @click="handleClose"
              class="w-8 h-8 rounded-full border border-white/15 bg-white/6 hover:bg-white/15 flex items-center justify-center text-white/80 hover:text-white cursor-pointer"
              title="退出纯享 (ESC)"
              aria-label="退出纯享"
            >
              <X class="w-4 h-4" />
            </button>
          </div>
        </header>

        <!-- 中央主舞台：全屏居中歌词 / MV 影院 -->
        <main class="relative z-10 flex-1 min-h-0 flex items-center justify-center px-4 sm:px-8 overflow-hidden">
          <!-- 模式 A：网易云风格居中大歌词 -->
          <div
            v-if="state.pureTab === 'lyric'"
            class="w-full max-w-4xl h-full flex flex-col items-center justify-center"
          >
            <div
              v-if="state.lyrics.length > 0"
              ref="pureLyricRef"
              class="w-full h-full overflow-y-auto pure-lyric-mask py-[36vh] space-y-5 text-center px-3 sm:px-6"
            >
              <div
                v-for="(line, i) in state.lyrics"
                :key="`${line.time}-${i}`"
                :data-pure-lyric-idx="i"
                @click="handleSeek(line.time)"
                class="cursor-pointer transition-all duration-300 px-3 py-1.5 rounded-md"
                :class="
                  i === activeLyricIndex
                    ? 'scale-[1.03] opacity-100'
                    : Math.abs(i - activeLyricIndex) <= 2
                      ? 'opacity-50 hover:opacity-80'
                      : 'opacity-28 hover:opacity-65'
                "
              >
                <div
                  class="font-serif-cn leading-snug tracking-wide transition-all duration-300"
                  :class="
                    i === activeLyricIndex
                      ? 'text-2xl sm:text-3xl md:text-[34px] font-bold text-[#fbf6ed] drop-shadow-[0_2px_18px_rgba(229,181,103,0.28)]'
                      : 'text-base sm:text-lg md:text-xl text-white/85'
                  "
                >
                  {{ splitLyric(line.text).main }}
                </div>
                <div
                  v-if="splitLyric(line.text).trans"
                  class="font-serif-cn mt-1.5 tracking-wide transition-all duration-300"
                  :class="
                    i === activeLyricIndex
                      ? 'text-sm sm:text-base md:text-lg text-[#e8c38a]/90'
                      : 'text-xs sm:text-sm text-white/55'
                  "
                >
                  {{ splitLyric(line.text).trans }}
                </div>
              </div>
            </div>

            <!-- 无歌词时：大幅水墨黑胶留声视觉 -->
            <div v-else class="flex flex-col items-center justify-center space-y-6 text-center">
              <div
                @click="handleTogglePlay"
                class="w-56 h-56 sm:w-72 sm:h-72 rounded-full p-3 shadow-2xl cursor-pointer flex items-center justify-center relative"
                style="background: #141416; border: 1px solid rgba(255,255,255,0.12);"
              >
                <div
                  class="w-full h-full rounded-full flex items-center justify-center vinyl-rotating"
                  :class="{ 'vinyl-paused': !state.isPlaying }"
                  style="background: repeating-radial-gradient(circle at center, #181715 0px, #181715 2px, #25221f 3px, #181715 5px);"
                >
                  <div
                    class="w-28 h-28 sm:w-36 sm:h-36 rounded-full overflow-hidden flex items-center justify-center shadow-xl"
                    style="border: 3px solid #121110; background: linear-gradient(135deg, #2d4f58, #44312d);"
                  >
                    <img
                      v-if="state.currentTrack.cover_url"
                      :src="state.currentTrack.cover_url"
                      :alt="state.currentTrack.title"
                      class="w-full h-full object-cover"
                    />
                    <span v-else class="font-serif-cn text-2xl font-bold tracking-widest text-[#f1e9dc]">
                      {{ state.currentTrack.title.slice(0, 2) }}
                    </span>
                  </div>
                </div>
              </div>
              <div class="space-y-1.5">
                <p class="font-serif-cn text-lg text-[#f4ede2]">「此时无声胜有声，静听曲中意。」</p>
                <p class="text-xs text-white/45">当前曲目暂无同步歌词</p>
              </div>
            </div>
          </div>

          <!-- 模式 B：纯享 MV 视频影院 -->
          <div
            v-else
            class="w-full h-full flex flex-col items-center justify-center py-2 relative"
          >
            <div class="relative w-full max-w-5xl max-h-full flex items-center justify-center">
              <video
                ref="mvVideoRef"
                :key="state.currentTrack.id + ':' + state.currentTrack.mv_url"
                :src="state.currentTrack.mv_url"
                playsinline
                preload="auto"
                @click="handleTogglePlay"
                @dblclick="toggleNativeFullscreen"
                @loadedmetadata="onMvLoadedMetadata"
                @timeupdate="onMvTimeUpdate"
                @play="onMvPlay"
                @pause="onMvPause"
                @ended="onMvEnded"
                class="w-full max-h-[68vh] rounded-lg shadow-[0_20px_60px_rgba(0,0,0,0.7)] bg-black object-contain cursor-pointer"
              />

              <!-- MV 悬浮单句字幕（可开关） -->
              <div
                v-if="showMvSubtitle && currentLyricText"
                class="absolute bottom-5 inset-x-4 flex justify-center pointer-events-none"
              >
                <div class="px-4 py-1.5 rounded-full bg-black/60 backdrop-blur-md text-center max-w-2xl">
                  <div class="font-serif-cn text-sm sm:text-base text-[#faf5ec] font-medium">
                    {{ splitLyric(currentLyricText).main }}
                  </div>
                  <div
                    v-if="splitLyric(currentLyricText).trans"
                    class="font-serif-cn text-xs text-[#e8c38a]/90 mt-0.5"
                  >
                    {{ splitLyric(currentLyricText).trans }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </main>

        <!-- 底部悬浮播控栏 -->
        <footer class="relative z-20 px-4 sm:px-10 pt-2 pb-5 sm:pb-6">
          <div class="max-w-4xl mx-auto space-y-3">
            <!-- 进度条 -->
            <div class="flex items-center gap-3 text-xs font-mono-num text-white/60">
              <span class="w-11">{{ formatDuration(state.currentTime) }}</span>
              <div class="relative flex-1 flex items-center h-5 group">
                <div class="w-full h-[3px] group-hover:h-[5px] transition-all rounded-full overflow-hidden bg-white/15">
                  <div
                    class="h-full rounded-full transition-all duration-150"
                    :style="{
                      width: `${progressPct}%`,
                      background: 'linear-gradient(90deg, #6ca89b, #d45d4c)',
                    }"
                  />
                </div>
                <input
                  type="range"
                  :min="0"
                  :max="state.duration || 100"
                  step="0.2"
                  :value="state.currentTime"
                  @input="onSeekInput"
                  class="absolute inset-0 w-full opacity-0 cursor-pointer"
                />
              </div>
              <span class="w-11 text-right">{{ formatDuration(state.duration) }}</span>
            </div>

            <!-- 控制按钮 -->
            <div class="flex items-center justify-between gap-3">
              <!-- 左：播放模式 + MV 字幕开关 -->
              <div class="flex items-center gap-2 flex-1">
                <button
                  type="button"
                  @click="cyclePlayMode"
                  class="px-2.5 py-1 rounded-full border border-white/15 bg-white/6 hover:bg-white/12 text-xs font-serif-cn text-white/75 cursor-pointer"
                >
                  {{ modeText }}
                </button>
                <button
                  v-if="state.pureTab === 'mv' && state.lyrics.length > 0"
                  type="button"
                  @click="showMvSubtitle = !showMvSubtitle"
                  class="px-2.5 py-1 rounded-full border text-xs font-serif-cn cursor-pointer transition"
                  :class="
                    showMvSubtitle
                      ? 'border-[#e5b567]/60 bg-[#e5b567]/15 text-[#f0cb8c]'
                      : 'border-white/15 bg-white/6 text-white/55 hover:text-white'
                  "
                >
                  词
                </button>
                <button
                  v-if="state.pureTab === 'mv'"
                  type="button"
                  @click="toggleNativeFullscreen"
                  class="hidden sm:inline-flex px-2.5 py-1 rounded-full border border-white/15 bg-white/6 hover:bg-white/12 text-xs text-white/70 cursor-pointer items-center gap-1"
                  title="视频全屏"
                >
                  <Maximize2 class="w-3 h-3" />
                  全屏
                </button>
              </div>

              <!-- 中：上一曲 / 播放暂停 / 下一曲 -->
              <div class="flex items-center gap-4 sm:gap-5">
                <button
                  type="button"
                  @click="prevTrack"
                  class="w-10 h-10 rounded-full border border-white/15 bg-white/6 hover:bg-white/15 flex items-center justify-center text-white/90 cursor-pointer transition"
                  aria-label="上一曲"
                >
                  <SkipBack class="w-4 h-4" />
                </button>
                <button
                  type="button"
                  @click="handleTogglePlay"
                  class="w-13 h-13 rounded-full flex items-center justify-center text-[#faf6ef] shadow-[0_6px_28px_rgba(196,69,54,0.45)] cursor-pointer transition hover:scale-105"
                  style="background: #c44536;"
                  :aria-label="state.isPlaying ? '暂停' : '播放'"
                >
                  <Pause v-if="state.isPlaying" class="w-5 h-5" />
                  <Play v-else class="w-5 h-5 ml-0.5" />
                </button>
                <button
                  type="button"
                  @click="nextTrack"
                  class="w-10 h-10 rounded-full border border-white/15 bg-white/6 hover:bg-white/15 flex items-center justify-center text-white/90 cursor-pointer transition"
                  aria-label="下一曲"
                >
                  <SkipForward class="w-4 h-4" />
                </button>
              </div>

              <!-- 右：音量 -->
              <div class="flex items-center justify-end gap-2 flex-1 text-white/65">
                <Volume2 class="w-4 h-4 shrink-0" />
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.02"
                  :value="state.volume"
                  @input="onVolumeInput"
                  class="w-20 sm:w-24 accent-[#c44536] cursor-pointer"
                />
              </div>
            </div>
          </div>
        </footer>

        <!-- 右侧滑出曲单抽屉 -->
        <Transition name="drawer-slide">
          <aside
            v-if="drawerOpen"
            class="absolute top-0 right-0 bottom-0 z-30 w-80 max-w-[86vw] bg-[#14161c]/95 backdrop-blur-xl border-l border-white/10 flex flex-col shadow-2xl"
          >
            <div class="px-4 py-4 border-b border-white/10 flex items-center justify-between">
              <div class="font-serif-cn text-sm font-bold tracking-widest text-[#f5efe6]">
                当前歌单（{{ state.tracks.length }}）
              </div>
              <button
                type="button"
                @click="drawerOpen = false"
                class="text-white/60 hover:text-white cursor-pointer"
              >
                <X class="w-4 h-4" />
              </button>
            </div>

            <!-- 歌单切换胶囊 -->
            <div v-if="state.playlists.length > 1" class="px-3 py-2.5 border-b border-white/8 flex gap-1.5 overflow-x-auto">
              <button
                v-for="pl in state.playlists"
                :key="pl.id"
                type="button"
                @click="selectPlaylist(pl.id, false)"
                class="px-2.5 py-1 rounded-full text-xs font-serif-cn whitespace-nowrap shrink-0 cursor-pointer transition"
                :class="
                  state.activePlaylistId === pl.id
                    ? 'bg-[#c44536] text-white'
                    : 'bg-white/8 text-white/65 hover:text-white'
                "
              >
                {{ pl.name }} ({{ pl.track_count ?? 0 }})
              </button>
            </div>

            <!-- 曲目清单 -->
            <div class="flex-1 overflow-y-auto divide-y divide-white/6 px-2 py-1">
              <div
                v-for="(t, i) in state.tracks"
                :key="t.id"
                @click="playTrack(t)"
                class="px-3 py-2.5 rounded-md cursor-pointer flex items-center justify-between gap-2 transition"
                :class="
                  state.currentTrack?.id === t.id
                    ? 'bg-[#c44536]/20 text-[#f8e7d2]'
                    : 'hover:bg-white/6 text-white/80'
                "
              >
                <div class="min-w-0 flex items-center gap-2.5">
                  <span class="w-5 text-[11px] font-mono-num text-center shrink-0" :class="state.currentTrack?.id === t.id ? 'text-[#e57566]' : 'text-white/40'">
                    {{ state.currentTrack?.id === t.id ? '♪' : String(i + 1).padStart(2, '0') }}
                  </span>
                  <div class="min-w-0">
                    <div class="font-serif-cn text-xs font-semibold truncate">{{ t.title }}</div>
                    <div class="text-[11px] text-white/45 truncate">{{ t.artist }}</div>
                  </div>
                </div>
                <div class="flex items-center gap-1 shrink-0">
                  <span
                    v-if="t.mv_url"
                    class="px-1.5 py-0.5 rounded text-[10px] font-mono-num bg-[#e5b567]/20 text-[#f0cb8c]"
                  >
                    MV
                  </span>
                  <span
                    v-if="t.lrc_url"
                    class="px-1.5 py-0.5 rounded text-[10px] font-mono-num bg-[#6ca89b]/20 text-[#9ad3c6]"
                  >
                    词
                  </span>
                </div>
              </div>
            </div>
          </aside>
        </Transition>

        <!-- 管理员：纯享内快速绑定 MV 弹窗 -->
        <div
          v-if="mvBindOpen"
          @click.self="mvBindOpen = false"
          class="fixed inset-0 z-40 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div class="w-full max-w-md rounded-lg border border-white/15 bg-[#171920] p-5 space-y-4 shadow-2xl">
            <div class="flex items-center justify-between">
              <h3 class="font-serif-cn text-base font-bold text-[#f6f1e8]">
                为《{{ state.currentTrack.title }}》关联 MV
              </h3>
              <button type="button" @click="mvBindOpen = false" class="text-white/55 hover:text-white cursor-pointer">
                <X class="w-4 h-4" />
              </button>
            </div>
            <div class="space-y-3 text-xs">
              <div>
                <label class="block text-white/60 mb-1.5">方式一：上传本地 MV 视频（mp4 / webm，≤150MB）</label>
                <input
                  type="file"
                  accept=".mp4,.webm,.mov,.m4v"
                  :disabled="mvBusy"
                  @change="onUploadMvFile"
                  class="w-full text-xs text-white/80 file:mr-3 file:py-1.5 file:px-3 file:rounded file:border-0 file:bg-[#c44536] file:text-white file:cursor-pointer"
                />
              </div>
              <div class="border-t border-white/10 pt-3">
                <label class="block text-white/60 mb-1.5">方式二：填写直链视频 URL</label>
                <div class="flex gap-2">
                  <input
                    v-model="mvUrlInput"
                    type="text"
                    placeholder="https://... 或 /media/music/mv/xxx.mp4"
                    class="flex-1 px-3 py-1.5 rounded border border-white/15 bg-black/30 text-white outline-none focus:border-[#e5b567]"
                  />
                  <button
                    type="button"
                    :disabled="mvBusy"
                    @click="onSaveMvUrl"
                    class="px-3.5 py-1.5 rounded bg-[#c44536] text-white font-serif-cn cursor-pointer disabled:opacity-50"
                  >
                    {{ mvBusy ? '保存中' : '保存' }}
                  </button>
                </div>
              </div>
              <p v-if="mvMsg" class="text-[#e5b567]">{{ mvMsg }}</p>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { Film, ListMusic, Maximize2, Pause, Play, SkipBack, SkipForward, Volume2, X } from 'lucide-vue-next'
import { api } from '@/api'
import { usePlayer } from '@/stores/player'
import { formatDuration } from '@/utils/lrc'

const {
  state,
  activeLyricIndex,
  currentLyricText,
  selectPlaylist,
  playTrack,
  togglePlay,
  seekTo,
  setVolume,
  cyclePlayMode,
  prevTrack,
  nextTrack,
  closePureMode,
  pauseAudioForMv,
  resumeAudioFromMv,
  updateTrackMvLocally,
} = usePlayer()

const pureLyricRef = ref<HTMLElement | null>(null)
const mvVideoRef = ref<HTMLVideoElement | null>(null)
const drawerOpen = ref(false)
const showMvSubtitle = ref(true)
const isAdmin = ref(false)

const mvBindOpen = ref(false)
const mvUrlInput = ref('')
const mvBusy = ref(false)
const mvMsg = ref('')

// 记录切到 MV 前的时间点，便于 video loadedmetadata 后无缝续播
let pendingMvSeekTime: number | null = null
let pendingMvAutoPlay = true

const hasMv = computed(() => Boolean(state.currentTrack?.mv_url))

const progressPct = computed(() =>
  state.duration > 0 ? Math.min(100, (state.currentTime / state.duration) * 100) : 0
)

const modeText = computed(() => {
  if (state.playMode === 'single') return '↻ 单曲循环'
  if (state.playMode === 'shuffle') return '⤮ 随机漫听'
  return '↻ 顺序循环'
})

function splitLyric(raw: string): { main: string; trans: string } {
  const idx = raw.indexOf('  /  ')
  if (idx >= 0) {
    return {
      main: raw.slice(0, idx).trim(),
      trans: raw.slice(idx + 5).trim(),
    }
  }
  return { main: raw, trans: '' }
}

function scrollLyricToActive(instant = false) {
  const idx = activeLyricIndex.value
  if (idx < 0 || !pureLyricRef.value) return
  const el = pureLyricRef.value.querySelector(`[data-pure-lyric-idx="${idx}"]`) as HTMLElement | null
  if (el) {
    const targetTop = el.offsetTop - pureLyricRef.value.clientHeight / 2 + el.clientHeight / 2
    pureLyricRef.value.scrollTo({
      top: Math.max(0, targetTop),
      behavior: instant ? 'auto' : 'smooth',
    })
  }
}

watch(activeLyricIndex, async () => {
  if (!state.pureOpen || state.pureTab !== 'lyric') return
  await nextTick()
  scrollLyricToActive(false)
})

watch(
  () => [state.pureOpen, state.pureTab] as const,
  async ([open, tab], [wasOpen, prevTab]) => {
    if (open) {
      document.body.style.overflow = 'hidden'
      api.authMe().then((r) => (isAdmin.value = r.authenticated)).catch(() => {})
      if (tab === 'lyric') {
        await nextTick()
        scrollLyricToActive(true)
      } else if (tab === 'mv' && !wasOpen) {
        // 直接以 MV 模式打开纯享
        pendingMvSeekTime = state.currentTime
        pendingMvAutoPlay = true
        pauseAudioForMv()
      }
    } else {
      document.body.style.overflow = ''
      drawerOpen.value = false
      mvBindOpen.value = false
      if (wasOpen && prevTab === 'mv' && mvVideoRef.value) {
        const t = mvVideoRef.value.currentTime || 0
        const wasPlaying = !mvVideoRef.value.paused
        mvVideoRef.value.pause()
        resumeAudioFromMv(t, wasPlaying)
      }
    }
  }
)

watch(
  () => state.currentTrack?.id,
  async () => {
    if (!state.pureOpen) return
    if (state.pureTab === 'mv') {
      if (state.currentTrack?.mv_url) {
        pendingMvSeekTime = 0
        pendingMvAutoPlay = true
        pauseAudioForMv()
      } else {
        state.pureTab = 'lyric'
      }
    } else {
      await nextTick()
      scrollLyricToActive(true)
    }
  }
)

function switchTab(nextTab: 'lyric' | 'mv') {
  if (nextTab === state.pureTab) return
  if (nextTab === 'mv') {
    if (!hasMv.value) return
    pendingMvSeekTime = state.currentTime
    pendingMvAutoPlay = state.isPlaying || state.currentTime === 0
    pauseAudioForMv()
    state.pureTab = 'mv'
  } else {
    const vid = mvVideoRef.value
    const t = vid ? vid.currentTime : state.currentTime
    const wasPlaying = vid ? !vid.paused : state.isPlaying
    if (vid) vid.pause()
    state.pureTab = 'lyric'
    resumeAudioFromMv(t, wasPlaying)
  }
}

function handleClose() {
  if (state.pureTab === 'mv' && mvVideoRef.value) {
    const t = mvVideoRef.value.currentTime || 0
    const wasPlaying = !mvVideoRef.value.paused
    mvVideoRef.value.pause()
    closePureMode()
    resumeAudioFromMv(t, wasPlaying)
  } else {
    closePureMode()
  }
}

function handleTogglePlay() {
  if (state.pureTab === 'mv' && mvVideoRef.value) {
    if (mvVideoRef.value.paused) {
      mvVideoRef.value.play().catch(() => {})
    } else {
      mvVideoRef.value.pause()
    }
  } else {
    togglePlay()
  }
}

function handleSeek(sec: number) {
  if (state.pureTab === 'mv' && mvVideoRef.value) {
    const maxD = Number.isFinite(mvVideoRef.value.duration) ? mvVideoRef.value.duration : state.duration
    const target = Math.max(0, Math.min(sec, maxD || 0))
    mvVideoRef.value.currentTime = target
    state.currentTime = target
  } else {
    seekTo(sec)
  }
}

function onSeekInput(e: Event) {
  handleSeek(Number((e.target as HTMLInputElement).value))
}

function onVolumeInput(e: Event) {
  const v = Number((e.target as HTMLInputElement).value)
  setVolume(v)
  if (mvVideoRef.value) mvVideoRef.value.volume = v
}

function onMvLoadedMetadata() {
  const vid = mvVideoRef.value
  if (!vid) return
  vid.volume = state.volume
  if (Number.isFinite(vid.duration) && vid.duration > 0) {
    state.duration = vid.duration
  }
  if (pendingMvSeekTime !== null) {
    const maxD = Number.isFinite(vid.duration) && vid.duration > 1 ? vid.duration - 0.5 : 0
    if (maxD > 0 && pendingMvSeekTime > 0 && pendingMvSeekTime < maxD) {
      vid.currentTime = pendingMvSeekTime
    }
    pendingMvSeekTime = null
  }
  if (pendingMvAutoPlay) {
    vid.play().catch(() => {
      state.isPlaying = false
    })
  }
}

function onMvTimeUpdate() {
  if (state.pureTab !== 'mv' || !mvVideoRef.value) return
  state.currentTime = mvVideoRef.value.currentTime
}

function onMvPlay() {
  if (state.pureTab !== 'mv') return
  pauseAudioForMv()
  state.isPlaying = true
}

function onMvPause() {
  if (state.pureTab !== 'mv') return
  state.isPlaying = false
}

function onMvEnded() {
  if (state.pureTab !== 'mv') return
  if (state.playMode === 'single' && mvVideoRef.value) {
    mvVideoRef.value.currentTime = 0
    mvVideoRef.value.play().catch(() => {})
  } else {
    nextTrack()
  }
}

function toggleNativeFullscreen() {
  const vid = mvVideoRef.value
  if (!vid) return
  if (document.fullscreenElement) {
    document.exitFullscreen().catch(() => {})
  } else {
    vid.requestFullscreen?.().catch(() => {})
  }
}

function openMvBindModal() {
  mvUrlInput.value = state.currentTrack?.mv_url || ''
  mvMsg.value = ''
  mvBindOpen.value = true
}

async function onUploadMvFile(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  const track = state.currentTrack
  if (!file || !track) return
  mvBusy.value = true
  mvMsg.value = '正在上传 MV 视频，请稍候…'
  try {
    const res = await api.adminUploadTrackMv(track.id, file)
    updateTrackMvLocally(track.id, res.mv_url)
    mvBindOpen.value = false
    switchTab('mv')
  } catch (err: any) {
    mvMsg.value = err?.message || '上传失败'
  } finally {
    mvBusy.value = false
    input.value = ''
  }
}

async function onSaveMvUrl() {
  const track = state.currentTrack
  if (!track) return
  mvBusy.value = true
  mvMsg.value = ''
  try {
    const url = mvUrlInput.value.trim()
    const res = await api.adminUpdateTrack(track.id, { mv_url: url })
    updateTrackMvLocally(track.id, res.mv_url ?? url)
    mvBindOpen.value = false
    if (url) switchTab('mv')
  } catch (err: any) {
    mvMsg.value = err?.message || '保存失败'
  } finally {
    mvBusy.value = false
  }
}

function onKeydown(e: KeyboardEvent) {
  if (!state.pureOpen) return
  const tag = (e.target as HTMLElement | null)?.tagName
  if (tag === 'INPUT' || tag === 'TEXTAREA') return
  if (e.key === 'Escape') {
    e.preventDefault()
    if (mvBindOpen.value) mvBindOpen.value = false
    else if (drawerOpen.value) drawerOpen.value = false
    else handleClose()
  } else if (e.key === ' ') {
    e.preventDefault()
    handleTogglePlay()
  } else if (e.key === 'ArrowLeft') {
    e.preventDefault()
    handleSeek(state.currentTime - 5)
  } else if (e.key === 'ArrowRight') {
    e.preventDefault()
    handleSeek(state.currentTime + 5)
  } else if (e.key.toLowerCase() === 'm' && hasMv.value) {
    e.preventDefault()
    switchTab(state.pureTab === 'mv' ? 'lyric' : 'mv')
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<style scoped>
.pure-ambient-mesh {
  background:
    radial-gradient(circle at 22% 28%, rgba(72, 128, 122, 0.34), transparent 48%),
    radial-gradient(circle at 78% 68%, rgba(188, 72, 56, 0.28), transparent 52%),
    radial-gradient(circle at 52% 18%, rgba(212, 168, 92, 0.16), transparent 44%),
    #0c0d11;
}

.pure-lyric-mask {
  -webkit-mask-image: linear-gradient(180deg, transparent 0%, #000 16%, #000 84%, transparent 100%);
  mask-image: linear-gradient(180deg, transparent 0%, #000 16%, #000 84%, transparent 100%);
  scrollbar-width: none;
}
.pure-lyric-mask::-webkit-scrollbar {
  display: none;
}

.pure-fade-enter-active,
.pure-fade-leave-active {
  transition: opacity 0.28s ease;
}
.pure-fade-enter-from,
.pure-fade-leave-to {
  opacity: 0;
}

.drawer-slide-enter-active,
.drawer-slide-leave-active {
  transition: transform 0.26s ease;
}
.drawer-slide-enter-from,
.drawer-slide-leave-to {
  transform: translateX(100%);
}
</style>
