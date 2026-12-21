<template>
  <div class="min-h-screen flex flex-col relative">
    <InkLandscape />
    <NavHeader @open-cmdk="cmdkOpen = true" @open-theme="themeOpen = true" />
    <div class="relative z-10 flex-1">
      <router-view />
    </div>
    <SiteFooter />
    <MiniMusicPill />
    <PurePlayerOverlay />
    <CmdKPalette :open="cmdkOpen" @close="cmdkOpen = false" />
    <ThemeDrawer :open="themeOpen" @close="themeOpen = false" />

    <!-- 自定义画卷关联歌单轻提示 -->
    <Teleport to="body">
      <div
        v-if="linkedPlaylistBanner"
        class="fixed bottom-5 left-4 sm:left-6 z-40 max-w-xs paper-card rounded-sm px-4 py-3 flex items-center justify-between gap-3 text-xs shadow-2xl ink-enter"
        style="background: var(--bg-card-solid); border-color: var(--line-strong);"
      >
        <div class="min-w-0">
          <div class="font-serif-cn font-semibold text-[var(--ink-primary)] truncate">
            {{ linkedPlaylistBanner.themeName }}
          </div>
          <div class="text-[var(--ink-muted)] truncate mt-0.5">
            ♪ 关联歌单《{{ linkedPlaylistBanner.playlistName }}》
          </div>
        </div>
        <div class="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            @click="playLinkedPlaylist"
            class="px-2.5 py-1 rounded-sm font-serif-cn ink-seal cursor-pointer"
          >
            随境听曲
          </button>
          <button
            type="button"
            @click="linkedPlaylistBanner = null"
            class="px-1 text-[var(--ink-muted)] cursor-pointer"
          >
            ×
          </button>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import InkLandscape from '@/components/InkLandscape.vue'
import NavHeader from '@/components/NavHeader.vue'
import SiteFooter from '@/components/SiteFooter.vue'
import CmdKPalette from '@/components/CmdKPalette.vue'
import MiniMusicPill from '@/components/MiniMusicPill.vue'
import PurePlayerOverlay from '@/components/PurePlayerOverlay.vue'
import ThemeDrawer from '@/components/ThemeDrawer.vue'
import { linkedPlaylistBanner } from '@/utils/theme'
import { usePlayer } from '@/stores/player'

const cmdkOpen = ref(false)
const themeOpen = ref(false)
const { selectPlaylist } = usePlayer()

async function playLinkedPlaylist() {
  if (!linkedPlaylistBanner.value) return
  const pid = linkedPlaylistBanner.value.playlistId
  linkedPlaylistBanner.value = null
  try {
    await selectPlaylist(pid, true)
  } catch {
    // 忽略
  }
}

function onKeydown(e: KeyboardEvent) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    cmdkOpen.value = !cmdkOpen.value
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>
