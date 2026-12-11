<template>
  <div>
    <div ref="proseRef" class="ink-prose" v-html="rendered.html" @click="onContentClick" />

    <!-- 图片灯箱 -->
    <Teleport to="body">
      <div
        v-if="lightboxSrc"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 cursor-zoom-out"
        style="background: rgba(12, 11, 9, 0.85); backdrop-filter: blur(6px);"
        @click="lightboxSrc = ''"
      >
        <img
          :src="lightboxSrc"
          alt="预览大图"
          class="max-w-[94vw] max-h-[90vh] object-contain rounded shadow-2xl"
        />
      </div>
    </Teleport>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { renderMarkdown, type TocHeading } from '@/utils/markdown'

const props = defineProps<{ content: string }>()
const emit = defineEmits<{ (e: 'headings', list: TocHeading[]): void }>()

const proseRef = ref<HTMLElement | null>(null)
const lightboxSrc = ref('')

const rendered = computed(() => renderMarkdown(props.content || ''))

watch(
  () => rendered.value.headings,
  (list) => emit('headings', list),
  { immediate: true }
)

async function onContentClick(e: MouseEvent) {
  const target = e.target as HTMLElement | null
  if (!target) return

  // 代码一键复制
  if (target.classList.contains('code-copy-btn')) {
    const raw = target.getAttribute('data-code')
    if (raw) {
      try {
        await navigator.clipboard.writeText(decodeURIComponent(raw))
        const old = target.textContent
        target.textContent = '已复制'
        window.setTimeout(() => {
          target.textContent = old || '复制'
        }, 1500)
      } catch {
        // 忽略剪贴板权限错误
      }
    }
    return
  }

  // 图片灯箱放大
  if (target.tagName === 'IMG') {
    const src = (target as HTMLImageElement).src
    if (src) lightboxSrc.value = src
  }
}
</script>
