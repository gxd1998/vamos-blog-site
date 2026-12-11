<template>
  <footer class="relative z-10 mt-16 border-t" style="border-color: var(--line-hair);">
    <div class="max-w-6xl mx-auto px-4 sm:px-6 py-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-[var(--ink-muted)]">
      <div class="flex items-center gap-3 font-serif-cn">
        <span class="px-1.5 py-0.5 rounded-[2px] text-[11px] ink-seal">一方隅</span>
        <span>人生到处知何似，应似飞鸿踏雪泥</span>
      </div>
      <div class="flex items-center gap-4 font-mono-num">
        <router-link to="/docs" class="hover:text-[var(--ink-primary)] transition">文稿</router-link>
        <router-link to="/weather" class="hover:text-[var(--ink-primary)] transition">天象</router-link>
        <router-link to="/calendar" class="hover:text-[var(--ink-primary)] transition">时令</router-link>
        <router-link to="/admin" class="hover:text-[var(--ink-primary)] transition">笔墨台</router-link>
        <span class="opacity-50">© {{ year }} Vamos</span>
      </div>
    </div>
  </footer>
</template>

<script setup lang="ts">
const year = new Date().getFullYear()
</script>
