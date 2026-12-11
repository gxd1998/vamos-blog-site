<template>
  <div class="min-h-screen flex flex-col relative">
    <InkLandscape />
    <NavHeader @open-cmdk="cmdkOpen = true" />
    <div class="relative z-10 flex-1">
      <router-view />
    </div>
    <SiteFooter />
    <MiniMusicPill />
    <CmdKPalette :open="cmdkOpen" @close="cmdkOpen = false" />
  </div>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import InkLandscape from '@/components/InkLandscape.vue'
import NavHeader from '@/components/NavHeader.vue'
import SiteFooter from '@/components/SiteFooter.vue'
import CmdKPalette from '@/components/CmdKPalette.vue'
import MiniMusicPill from '@/components/MiniMusicPill.vue'

const cmdkOpen = ref(false)

function onKeydown(e: KeyboardEvent) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    cmdkOpen.value = !cmdkOpen.value
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>
