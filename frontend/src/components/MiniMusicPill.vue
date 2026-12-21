<template>
  <Transition name="mini-fade">
    <div
      v-if="visible"
      class="fixed bottom-5 right-4 sm:right-6 z-40 max-w-[calc(100vw-2rem)] sm:w-[360px] rounded-full px-3 py-2 flex items-center gap-3 border shadow-2xl"
      style="background: var(--bg-card-solid); border-color: var(--line-strong); backdrop-filter: blur(16px);"
    >
      <!-- 迷你旋转唱片 -->
      <router-link
        to="/music"
        title="展开留声机"
        class="relative w-10 h-10 rounded-full overflow-hidden shrink-0 border-2 vinyl-rotating flex items-center justify-center"
        :class="{ 'vinyl-paused': !state.isPlaying }"
        style="border-color: var(--ink-primary); background: #1e1c1a;"
      >
        <img
          v-if="state.currentTrack?.cover_url"
          :src="state.currentTrack.cover_url"
          :alt="state.currentTrack.title"
          class="w-full h-full object-cover"
        />
        <span v-else class="font-serif-cn text-[11px] text-[#ebe4d8]">
          {{ (state.currentTrack?.title || '乐').slice(0, 2) }}
        </span>
        <span
          class="absolute inset-0 m-auto w-2.5 h-2.5 rounded-full"
          style="background: var(--bg-paper); border: 1.5px solid var(--seal-red);"
        />
      </router-link>

      <!-- 曲名 + 实时单句歌词 -->
      <router-link to="/music" class="min-w-0 flex-1 block">
        <div class="flex items-center gap-1.5">
          <span class="font-serif-cn text-xs font-bold text-[var(--ink-primary)] truncate">
            {{ state.currentTrack?.title }}
          </span>
          <span class="text-[11px] text-[var(--ink-muted)] truncate">
            {{ state.currentTrack?.artist }}
          </span>
        </div>
        <div class="font-serif-cn text-xs truncate mt-0.5 text-[var(--seal-red)]">
          {{ currentLyricText || (state.isPlaying ? '正在留声播放…' : '已暂停') }}
        </div>
      </router-link>

      <!-- 播控 -->
      <div class="flex items-center gap-1 shrink-0">
        <button
          type="button"
          @click="openPureMode()"
          class="w-7 h-7 rounded-full flex items-center justify-center text-[var(--ink-secondary)] hover:text-[var(--seal-red)] cursor-pointer"
          title="全屏纯享"
          aria-label="全屏纯享"
        >
          <Maximize2 class="w-3.5 h-3.5" />
        </button>
        <button
          type="button"
          @click="togglePlay"
          class="w-8 h-8 rounded-full flex items-center justify-center text-[#f7f4ee] cursor-pointer transition hover:opacity-90"
          style="background: var(--seal-red);"
          :aria-label="state.isPlaying ? '暂停' : '播放'"
        >
          <Pause v-if="state.isPlaying" class="w-3.5 h-3.5" />
          <Play v-else class="w-3.5 h-3.5 ml-0.5" />
        </button>
        <button
          type="button"
          @click="nextTrack"
          class="w-7 h-7 rounded-full flex items-center justify-center text-[var(--ink-secondary)] hover:text-[var(--ink-primary)] cursor-pointer"
          aria-label="下一曲"
        >
          <SkipForward class="w-3.5 h-3.5" />
        </button>
      </div>
    </div>
  </Transition>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { Maximize2, Pause, Play, SkipForward } from 'lucide-vue-next'
import { usePlayer } from '@/stores/player'

const route = useRoute()
const { state, currentLyricText, togglePlay, nextTrack, openPureMode } = usePlayer()

const visible = computed(() => {
  if (state.pureOpen || route.path.startsWith('/music') || route.path.startsWith('/novel/read')) return false
  return Boolean(state.currentTrack && (state.isPlaying || state.currentTime > 0))
})
</script>

<style scoped>
.mini-fade-enter-active,
.mini-fade-leave-active {
  transition: all 0.3s ease;
}
.mini-fade-enter-from,
.mini-fade-leave-to {
  opacity: 0;
  transform: translateY(14px);
}
</style>
