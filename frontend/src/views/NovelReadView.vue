<template>
  <!-- ==================== 模式 A：番茄 App 风格全屏点击/滑动翻页模式（挂载至 body 彻底隔绝页眉页脚） ==================== -->
  <Teleport to="body">
    <div
      v-if="prefs.mode === 'paged'"
      class="fixed inset-0 z-40 flex flex-col select-none overflow-hidden transition-colors duration-300"
      :style="pagedSurfaceStyle"
      style="height: 100dvh; padding-top: env(safe-area-inset-top); padding-bottom: env(safe-area-inset-bottom);"
    >
    <!-- 顶部极细常驻状态眉 -->
    <div class="h-9 px-5 flex items-center justify-between text-[11px] opacity-60 shrink-0">
      <span class="font-serif-cn truncate max-w-[70%]">{{ chapter?.title || chapter?.book_title || '载入中…' }}</span>
      <span class="font-mono-num shrink-0">{{ clock }}</span>
    </div>

    <!-- 中间多栏分页阅读视口（左30%上一页 / 中40%菜单 / 右30%下一页 + 左右滑动） -->
    <div
      ref="viewportRef"
      class="flex-1 min-h-0 w-full relative overflow-hidden"
      @touchstart.passive="onTouchStart"
      @touchmove="onTouchMove"
      @touchend="onTouchEnd"
      @click="onViewportClick"
    >
      <div v-if="loading && !chapter" class="h-full flex items-center justify-center text-xs font-serif-cn opacity-60">
        展卷加载中…
      </div>

      <div
        v-else-if="chapter"
        ref="contentRef"
        class="relative h-full font-serif-cn box-border"
        :style="pagedColumnsStyle"
      >
        <!-- 章节标题置于第一页顶部 -->
        <h1
          class="font-serif-cn font-bold leading-snug mb-5 pb-3 border-b"
          :style="{ fontSize: `${prefs.fontSize + 5}px`, borderColor: currentPalette.line }"
        >
          {{ chapter.title }}
        </h1>

        <p
          v-for="(para, idx) in paragraphs"
          :key="idx"
          class="indent-[2em] tracking-wide text-justify"
          :class="idx === paragraphs.length - 1 ? 'mb-0' : 'mb-4'"
          :style="{ fontSize: `${prefs.fontSize}px`, lineHeight: prefs.lineHeight }"
        >
          {{ para }}<span
            v-if="idx === paragraphs.length - 1"
            :ref="setEndMarker"
            class="inline-block w-0 h-0 align-baseline"
            aria-hidden="true"
          />
        </p>
      </div>

      <!-- 首次使用三区点击指引蒙层 -->
      <div
        v-if="showTapHint"
        @click.stop="dismissTapHint"
        class="absolute inset-0 z-30 grid grid-cols-10 text-xs font-serif-cn text-white"
        style="background: rgba(15, 14, 12, 0.72); backdrop-filter: blur(2px);"
      >
        <div class="col-span-3 flex flex-col items-center justify-center border-r border-dashed border-white/25 px-2 text-center gap-1.5">
          <span class="text-lg">←</span>
          <span>点击左侧</span>
          <span class="opacity-70 text-[11px]">上一页</span>
        </div>
        <div class="col-span-4 flex flex-col items-center justify-center border-r border-dashed border-white/25 px-2 text-center gap-1.5">
          <span class="text-lg">☰</span>
          <span>点击中间</span>
          <span class="opacity-70 text-[11px]">调字体 · 纸色 · 目录</span>
          <span class="mt-4 px-3 py-1 rounded-full bg-white/15 text-[11px]">轻触任意处开始阅读</span>
        </div>
        <div class="col-span-3 flex flex-col items-center justify-center px-2 text-center gap-1.5">
          <span class="text-lg">→</span>
          <span>点击右侧</span>
          <span class="opacity-70 text-[11px]">下一页</span>
        </div>
      </div>

      <!-- 边缘提示轻气泡 -->
      <Transition name="toast-fade">
        <div
          v-if="edgeToast"
          class="pointer-events-none absolute bottom-6 left-1/2 -translate-x-1/2 z-30 px-4 py-1.5 rounded-full text-xs font-serif-cn shadow-lg"
          style="background: rgba(20, 18, 16, 0.85); color: #f7f4ee;"
        >
          {{ edgeToast }}
        </div>
      </Transition>
    </div>

    <!-- 柔光护眼降蓝光滤镜遮罩（完全透传点击与手势） -->
    <div
      v-if="prefs.eyeFilter"
      class="pointer-events-none fixed inset-0 z-[55] transition-opacity duration-300"
      :style="{
        background: prefs.paper === 'ink' ? 'rgba(255, 176, 84, 0.08)' : 'rgba(255, 198, 112, 0.16)',
        mixBlendMode: 'multiply',
      }"
      aria-hidden="true"
    />

    <!-- 底部极细常驻页码脚 -->
    <div class="h-8 px-5 flex items-center justify-between text-[11px] font-mono-num opacity-60 shrink-0">
      <span>第 {{ chapter?.chapter_index || 1 }} / {{ chapter?.total_chapters || 1 }} 章</span>
      <span>{{ currentPage + 1 }} / {{ totalPages }} 页</span>
    </div>

    <!-- ========== 点击中间呼出的顶部返回栏 ========== -->
    <Transition name="bar-top">
      <div
        v-if="menuOpen"
        class="fixed top-0 left-0 right-0 z-50 px-4 py-3 flex items-center justify-between gap-3 border-b shadow-xl"
        :style="{
          background: currentPalette.panel,
          borderColor: currentPalette.line,
          color: currentPalette.text,
          paddingTop: 'max(0.75rem, env(safe-area-inset-top))',
        }"
        @click.stop
      >
        <button
          type="button"
          @click="goBookDetail"
          class="inline-flex items-center gap-1.5 text-sm font-serif-cn shrink-0 cursor-pointer"
        >
          <ArrowLeft class="w-4 h-4" />
          <span>书目</span>
        </button>

        <div class="text-xs font-serif-cn font-semibold truncate text-center flex-1">
          {{ chapter?.book_title }}
        </div>

        <div class="flex items-center gap-2 shrink-0">
          <!-- 若留声机正在播歌，顶部提供一键控音 -->
          <button
            v-if="playerState.currentTrack"
            type="button"
            @click="toggleMusicPlay"
            class="px-2 py-1 rounded-sm border text-[11px] font-serif-cn cursor-pointer"
            :style="{ borderColor: currentPalette.line }"
          >
            {{ playerState.isPlaying ? '♪ 暂停' : '♪ 续听' }}
          </button>
          <button
            type="button"
            @click="setPref('mode', 'scroll'); menuOpen = false"
            class="px-2 py-1 rounded-sm border text-[11px] font-serif-cn cursor-pointer"
            :style="{ borderColor: currentPalette.line }"
          >
            滚动版
          </button>
        </div>
      </div>
    </Transition>

    <!-- ========== 点击中间呼出的底部控制栏 + 排版抽屉 ========== -->
    <Transition name="bar-bottom">
      <div
        v-if="menuOpen"
        class="fixed bottom-0 left-0 right-0 z-50 border-t shadow-2xl"
        :style="{
          background: currentPalette.panel,
          borderColor: currentPalette.line,
          color: currentPalette.text,
          paddingBottom: 'max(0.75rem, env(safe-area-inset-bottom))',
        }"
        @click.stop
      >
        <!-- 展开的字体/纸色/行距设置面板 -->
        <div
          v-if="panelTab === 'style'"
          class="px-5 py-4 border-b space-y-4 text-xs"
          :style="{ borderColor: currentPalette.line }"
        >
          <!-- 字号 -->
          <div class="flex items-center justify-between gap-4">
            <span class="font-serif-cn opacity-75 w-10 shrink-0">字号</span>
            <div class="flex-1 flex items-center gap-3">
              <button
                type="button"
                @click="changeFontSize(-1)"
                class="flex-1 py-1.5 rounded-full border font-serif-cn text-sm cursor-pointer"
                :style="{ borderColor: currentPalette.line }"
              >
                A-
              </button>
              <span class="font-mono-num w-10 text-center font-semibold">{{ prefs.fontSize }}</span>
              <button
                type="button"
                @click="changeFontSize(1)"
                class="flex-1 py-1.5 rounded-full border font-serif-cn text-sm cursor-pointer"
                :style="{ borderColor: currentPalette.line }"
              >
                A+
              </button>
            </div>
          </div>

          <!-- 行距 -->
          <div class="flex items-center justify-between gap-4">
            <span class="font-serif-cn opacity-75 w-10 shrink-0">行距</span>
            <div class="flex-1 grid grid-cols-3 gap-2">
              <button
                v-for="lh in lineHeightOptions"
                :key="lh.val"
                type="button"
                @click="setPref('lineHeight', lh.val)"
                class="py-1.5 rounded-full border font-serif-cn cursor-pointer transition"
                :style="
                  prefs.lineHeight === lh.val
                    ? 'border-color: var(--seal-red); color: var(--seal-red); font-weight: 600;'
                    : { borderColor: currentPalette.line }
                "
              >
                {{ lh.label }}
              </button>
            </div>
          </div>

          <!-- 纸色 -->
          <div class="flex items-center justify-between gap-4">
            <span class="font-serif-cn opacity-75 w-10 shrink-0">纸色</span>
            <div class="flex-1 grid grid-cols-5 gap-2">
              <button
                v-for="p in paperOptions"
                :key="p.id"
                type="button"
                @click="setPref('paper', p.id)"
                class="py-1.5 rounded-lg border font-serif-cn cursor-pointer flex flex-col items-center justify-center gap-1 transition text-[11px]"
                :style="
                  prefs.paper === p.id
                    ? 'border-color: var(--seal-red); color: var(--seal-red); font-weight: 600;'
                    : { borderColor: currentPalette.line }
                "
              >
                <span
                  class="w-5 h-5 rounded-full border shadow-inner"
                  :style="{
                    background: p.swatch,
                    borderColor: prefs.paper === p.id ? 'var(--seal-red)' : currentPalette.line,
                  }"
                />
                <span>{{ p.short }}</span>
              </button>
            </div>
          </div>

          <!-- 柔光护眼滤镜 -->
          <div class="flex items-center justify-between gap-4">
            <span class="font-serif-cn opacity-75 w-10 shrink-0">柔光</span>
            <div class="flex-1 flex items-center justify-between gap-2">
              <span class="text-[11px] opacity-70 font-serif-cn">降低蓝光与屏幕刺眼度（可叠加任意纸色）</span>
              <button
                type="button"
                @click="setPref('eyeFilter', !prefs.eyeFilter)"
                class="px-3 py-1 rounded-full border font-serif-cn cursor-pointer shrink-0 transition"
                :style="
                  prefs.eyeFilter
                    ? 'border-color: var(--seal-red); background: var(--seal-red); color: #fff; font-weight: 600;'
                    : { borderColor: currentPalette.line }
                "
              >
                {{ prefs.eyeFilter ? '护眼已开' : '开启护眼' }}
              </button>
            </div>
          </div>

          <!-- 翻页方式 -->
          <div class="flex items-center justify-between gap-4">
            <span class="font-serif-cn opacity-75 w-10 shrink-0">翻页</span>
            <div class="flex-1 grid grid-cols-2 gap-2">
              <button
                type="button"
                @click="setPref('mode', 'paged')"
                class="py-1.5 rounded-full border font-serif-cn cursor-pointer"
                style="border-color: var(--seal-red); color: var(--seal-red); font-weight: 600;"
              >
                点击 / 左右翻页
              </button>
              <button
                type="button"
                @click="setPref('mode', 'scroll'); menuOpen = false"
                class="py-1.5 rounded-full border font-serif-cn cursor-pointer"
                :style="{ borderColor: currentPalette.line }"
              >
                上下滚动
              </button>
            </div>
          </div>
        </div>

        <!-- 章节切换进度条 -->
        <div
          v-if="chapter"
          class="px-5 py-3 flex items-center gap-3 text-xs border-b"
          :style="{ borderColor: currentPalette.line }"
        >
          <button
            type="button"
            :disabled="!chapter.has_prev"
            @click="goChapter(chapter.chapter_index - 1, 'first'); menuOpen = false"
            class="font-serif-cn shrink-0 cursor-pointer disabled:opacity-35"
          >
            上一章
          </button>
          <input
            type="range"
            :min="1"
            :max="chapter.total_chapters || 1"
            :value="chapter.chapter_index"
            @change="onChapterSliderChange"
            class="flex-1 accent-[var(--seal-red)] cursor-pointer"
          />
          <button
            type="button"
            :disabled="!chapter.has_next"
            @click="goChapter(chapter.chapter_index + 1, 'first'); menuOpen = false"
            class="font-serif-cn shrink-0 cursor-pointer disabled:opacity-35"
          >
            下一章
          </button>
        </div>

        <!-- 底部 4 个主操作按钮 -->
        <div class="grid grid-cols-4 py-2.5 text-center text-[11px] font-serif-cn">
          <button
            type="button"
            @click="openCatalog(); menuOpen = false"
            class="flex flex-col items-center gap-1 py-1 cursor-pointer opacity-85 hover:opacity-100"
          >
            <List class="w-4 h-4" />
            <span>目录</span>
          </button>
          <button
            type="button"
            @click="toggleReaderNight"
            class="flex flex-col items-center gap-1 py-1 cursor-pointer opacity-85 hover:opacity-100"
          >
            <Sun v-if="prefs.paper === 'ink'" class="w-4 h-4" />
            <Moon v-else class="w-4 h-4" />
            <span>{{ prefs.paper === 'ink' ? '日间' : '夜间' }}</span>
          </button>
          <button
            type="button"
            @click="panelTab = panelTab === 'style' ? '' : 'style'"
            class="flex flex-col items-center gap-1 py-1 cursor-pointer transition"
            :style="panelTab === 'style' ? 'color: var(--seal-red); font-weight: 600;' : 'opacity: 0.85;'"
          >
            <Type class="w-4 h-4" />
            <span>字体设置</span>
          </button>
          <button
            type="button"
            @click="showTapHint = true; menuOpen = false"
            class="flex flex-col items-center gap-1 py-1 cursor-pointer opacity-85 hover:opacity-100"
          >
            <HelpCircle class="w-4 h-4" />
            <span>翻页指引</span>
          </button>
        </div>
      </div>
    </Transition>
    </div>
  </Teleport>

  <!-- ==================== 模式 B：经典上下滚动模式（桌面端默认 / 随时可切） ==================== -->
  <div v-if="prefs.mode !== 'paged'" class="min-h-[85vh] py-6 px-3 sm:px-6 transition-colors duration-300 relative" :style="scrollSurfaceStyle">
    <div
      v-if="prefs.eyeFilter"
      class="pointer-events-none fixed inset-0 z-40 transition-opacity duration-300"
      :style="{
        background: prefs.paper === 'ink' ? 'rgba(255, 176, 84, 0.08)' : 'rgba(255, 198, 112, 0.16)',
        mixBlendMode: 'multiply',
      }"
      aria-hidden="true"
    />
    <div class="mx-auto transition-all duration-200" :style="{ maxWidth: `${prefs.maxWidth}px` }">
      <!-- 顶部极简阅读工具条 -->
      <div
        class="flex flex-wrap items-center justify-between gap-2 pb-4 mb-6 border-b text-xs"
        style="border-color: var(--line-hair);"
      >
        <div class="flex items-center gap-2 min-w-0">
          <button type="button" @click="goBookDetail" class="hover:text-[var(--seal-red)] font-serif-cn shrink-0 cursor-pointer">
            ← {{ chapter?.book_title || '返回目录' }}
          </button>
          <span v-if="chapter" class="opacity-40">/</span>
          <span v-if="chapter" class="font-mono-num opacity-70 shrink-0">
            {{ chapter.chapter_index }} / {{ chapter.total_chapters }}
          </span>
        </div>

        <div class="flex items-center gap-1.5">
          <button
            type="button"
            @click="setPref('mode', 'paged')"
            class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
            title="切换为番茄 App 风格全屏点击翻页"
          >
            点击翻页
          </button>
          <button
            type="button"
            @click="openCatalog"
            class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer"
            style="border-color: var(--line-strong);"
          >
            目录
          </button>
          <button
            type="button"
            @click="settingsOpen = !settingsOpen"
            class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer"
            style="border-color: var(--line-strong);"
          >
            排版
          </button>
        </div>
      </div>

      <!-- 排版设置浮层 -->
      <div
        v-if="settingsOpen"
        class="mb-6 p-4 rounded-sm border space-y-3 text-xs"
        style="background: var(--bg-card); border-color: var(--line-strong);"
      >
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">纸色：</span>
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="p in paperOptions"
              :key="p.id"
              type="button"
              @click="setPref('paper', p.id)"
              class="px-3 py-1 rounded-sm border font-serif-cn cursor-pointer"
              :style="prefs.paper === p.id ? 'border-color: var(--seal-red); color: var(--seal-red);' : 'border-color: var(--line-hair);'"
            >
              {{ p.label }}
            </button>
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">柔光护眼滤镜：</span>
          <button
            type="button"
            @click="setPref('eyeFilter', !prefs.eyeFilter)"
            class="px-3 py-1 rounded-sm border font-serif-cn cursor-pointer"
            :style="prefs.eyeFilter ? 'border-color: var(--seal-red); color: var(--seal-red); font-weight: 600;' : 'border-color: var(--line-hair);'"
          >
            {{ prefs.eyeFilter ? '已开启（降蓝光）' : '未开启' }}
          </button>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">字号：{{ prefs.fontSize }}px</span>
          <div class="flex items-center gap-2">
            <button type="button" @click="changeFontSize(-1)" class="px-2.5 py-0.5 rounded border cursor-pointer" style="border-color: var(--line-hair);">A-</button>
            <button type="button" @click="changeFontSize(1)" class="px-2.5 py-0.5 rounded border cursor-pointer" style="border-color: var(--line-hair);">A+</button>
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">行距：</span>
          <div class="flex gap-1.5">
            <button
              v-for="lh in lineHeightOptions"
              :key="lh.val"
              type="button"
              @click="setPref('lineHeight', lh.val)"
              class="px-2.5 py-0.5 rounded border font-serif-cn cursor-pointer"
              :style="prefs.lineHeight === lh.val ? 'border-color: var(--seal-red); color: var(--seal-red);' : 'border-color: var(--line-hair);'"
            >
              {{ lh.label }}
            </button>
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3">
          <span class="font-serif-cn">版宽：</span>
          <div class="flex gap-1.5">
            <button
              v-for="w in [680, 780, 920]"
              :key="w"
              type="button"
              @click="setPref('maxWidth', w)"
              class="px-2.5 py-0.5 rounded border font-mono-num cursor-pointer"
              :style="prefs.maxWidth === w ? 'border-color: var(--seal-red); color: var(--seal-red);' : 'border-color: var(--line-hair);'"
            >
              {{ w }}px
            </button>
          </div>
        </div>
      </div>

      <!-- 正文 -->
      <div v-if="loading" class="space-y-4 py-12">
        <div class="h-8 w-1/2 rounded animate-pulse" style="background: var(--code-bg);" />
        <div class="h-96 rounded animate-pulse" style="background: var(--code-bg);" />
      </div>

      <article v-else-if="chapter" class="space-y-7 ink-enter">
        <header class="space-y-2 pb-4 border-b" style="border-color: var(--line-hair);">
          <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold leading-snug">
            {{ chapter.title }}
          </h1>
          <div class="text-xs font-mono-num opacity-65">
            本回 {{ chapter.word_count }} 字 · 键盘 ← / → 快速翻章
          </div>
        </header>

        <div
          class="font-serif-cn space-y-5 tracking-wide"
          :style="{ fontSize: `${prefs.fontSize}px`, lineHeight: prefs.lineHeight }"
        >
          <p v-for="(para, idx) in paragraphs" :key="idx" class="indent-[2em]">
            {{ para }}
          </p>
        </div>

        <!-- 底部翻章栏 -->
        <nav
          class="pt-8 mt-10 border-t grid grid-cols-3 gap-3 text-center text-sm font-serif-cn"
          style="border-color: var(--line-hair);"
        >
          <button
            type="button"
            :disabled="!chapter.has_prev"
            @click="goChapter(chapter.chapter_index - 1, 'first')"
            class="py-3 rounded-sm border cursor-pointer disabled:opacity-30 hover:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
          >
            ← 上一章
          </button>
          <button
            type="button"
            @click="openCatalog"
            class="py-3 rounded-sm border cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-strong);"
          >
            目录 ({{ chapter.chapter_index }}/{{ chapter.total_chapters }})
          </button>
          <button
            type="button"
            :disabled="!chapter.has_next"
            @click="goChapter(chapter.chapter_index + 1, 'first')"
            class="py-3 rounded-sm ink-seal cursor-pointer disabled:opacity-30"
          >
            下一章 →
          </button>
        </nav>
      </article>
    </div>
  </div>

  <!-- ==================== 共用：侧滑章节目录抽屉 ==================== -->
  <Teleport to="body">
    <div
      v-if="catalogOpen"
      class="fixed inset-0 z-[60] flex justify-end"
      style="background: rgba(12, 11, 9, 0.55); backdrop-filter: blur(4px);"
      @click.self="catalogOpen = false"
    >
      <div
        class="w-full max-w-sm h-full flex flex-col border-l shadow-2xl"
        style="background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);"
      >
        <div class="p-4 border-b flex items-center justify-between gap-2" style="border-color: var(--line-hair);">
          <span class="font-serif-cn font-bold text-sm">章节目录 ({{ allChapters.length }})</span>
          <div class="flex items-center gap-2 text-xs">
            <button type="button" @click="catReversed = !catReversed" class="px-2 py-0.5 rounded border cursor-pointer" style="border-color: var(--line-hair);">
              {{ catReversed ? '倒序 ↓' : '正序 ↑' }}
            </button>
            <button type="button" @click="catalogOpen = false" class="px-2 py-1 cursor-pointer">关闭</button>
          </div>
        </div>
        <div class="p-3 border-b" style="border-color: var(--line-hair);">
          <input
            v-model="catQuery"
            type="text"
            placeholder="快速定位章节…"
            class="w-full px-3 py-1.5 text-xs rounded-sm border bg-transparent outline-none"
            style="border-color: var(--line-hair);"
          />
        </div>
        <div ref="catalogListRef" class="flex-1 overflow-y-auto p-2 space-y-0.5 text-xs">
          <button
            v-for="c in filteredCatalog"
            :key="c.chapter_index"
            :data-ch-idx="c.chapter_index"
            type="button"
            @click="goChapter(c.chapter_index, 'first'); catalogOpen = false"
            class="w-full text-left px-3 py-2 rounded-sm truncate cursor-pointer block transition hover:bg-[var(--seal-red-soft)]"
            :style="
              chapter?.chapter_index === c.chapter_index
                ? 'color: var(--seal-red); font-weight: 600; background: var(--seal-red-soft);'
                : 'color: var(--ink-secondary);'
            "
          >
            {{ c.title }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, HelpCircle, List, Moon, Sun, Type } from 'lucide-vue-next'
import { api, type NovelChapterDetail, type NovelChapterMeta } from '@/api'
import { usePlayer } from '@/stores/player'
import { setNativeReaderMode, syncStatusBar } from '@/utils/nativeBridge'
import { activeTheme } from '@/utils/theme'

const route = useRoute()
const router = useRouter()
const bookId = computed(() => String(route.params.bookId || ''))
const { state: playerState, togglePlay: toggleMusicPlay } = usePlayer()

const loading = ref(true)
const chapter = ref<NovelChapterDetail | null>(null)
const settingsOpen = ref(false)
const catalogOpen = ref(false)
const allChapters = ref<NovelChapterMeta[]>([])
const catQuery = ref('')
const catReversed = ref(false)
const catalogListRef = ref<HTMLElement | null>(null)

// 番茄风分页状态
const viewportRef = ref<HTMLElement | null>(null)
const contentRef = ref<HTMLElement | null>(null)
const endMarkerRef = ref<HTMLElement | null>(null)
const vpWidth = ref(typeof window !== 'undefined' ? window.innerWidth : 390)
const currentPage = ref(0)
const totalPages = ref(1)
const dragOffsetX = ref(0)
const isSwiping = ref(false)
const disableTransition = ref(false)
const chapterSlideX = ref(0)
const chapterOpacity = ref(1)
const menuOpen = ref(false)
const panelTab = ref<'' | 'style'>('')
const edgeToast = ref('')
const clock = ref('')
const showTapHint = ref(false)

const chapterCache = new Map<string, NovelChapterDetail>()
let pendingPageTarget: 'first' | 'last' | number = 'first'
let pendingTransitionDir: 'next' | 'prev' | 'none' = 'none'
let loadSeq = 0
let lastDayPaper = 'xuan'

function setEndMarker(el: unknown) {
  endMarkerRef.value = (el as HTMLElement | null) || null
}

const paperOptions = [
  { id: 'xuan', label: '宣纸暖白', short: '宣纸', swatch: '#f6f2e9' },
  { id: 'parchment', label: '古卷羊皮', short: '羊皮', swatch: '#eadcc3' },
  { id: 'eyecare', label: '经典护眼绿', short: '护眼', swatch: '#cce8cf' },
  { id: 'jade', label: '清浅豆沙', short: '豆沙', swatch: '#e3ede3' },
  { id: 'ink', label: '徽墨夜读', short: '徽墨', swatch: '#141311' },
]

const lineHeightOptions = [
  { label: '紧凑', val: 1.7 },
  { label: '适中', val: 1.95 },
  { label: '舒展', val: 2.2 },
]

const isMobileDefault = typeof window !== 'undefined' ? window.innerWidth < 768 : false
const savedPrefs = JSON.parse(localStorage.getItem('vamos-novel-prefs') || '{}')
const prefs = reactive({
  mode: (savedPrefs.mode || (isMobileDefault ? 'paged' : 'scroll')) as 'paged' | 'scroll',
  paper: (savedPrefs.paper && savedPrefs.paper !== 'auto' ? savedPrefs.paper : 'xuan') as string,
  eyeFilter: Boolean(savedPrefs.eyeFilter),
  fontSize: Number(savedPrefs.fontSize) || (isMobileDefault ? 20 : 19),
  lineHeight: Number(savedPrefs.lineHeight) || 1.95,
  maxWidth: Number(savedPrefs.maxWidth) || 780,
})

const currentPalette = computed(() => {
  if (prefs.paper === 'parchment') {
    return { bg: '#eadcc3', text: '#2b2216', panel: '#e2d2b5', line: 'rgba(43,34,22,0.14)' }
  }
  if (prefs.paper === 'eyecare') {
    return { bg: '#cce8cf', text: '#1f3324', panel: '#bdddc1', line: 'rgba(31,51,36,0.14)' }
  }
  if (prefs.paper === 'jade') {
    return { bg: '#e3ede3', text: '#1d2b20', panel: '#d8e6d8', line: 'rgba(29,43,32,0.14)' }
  }
  if (prefs.paper === 'ink') {
    return { bg: '#131210', text: '#d8d0c2', panel: '#1d1b18', line: 'rgba(236,229,216,0.12)' }
  }
  return { bg: '#f6f2e9', text: '#1c1a17', panel: '#efe9dc', line: 'rgba(28,26,23,0.12)' }
})

const pagedSurfaceStyle = computed(() => ({
  backgroundColor: currentPalette.value.bg,
  color: currentPalette.value.text,
}))

const scrollSurfaceStyle = computed(() => ({
  backgroundColor: currentPalette.value.bg,
  color: currentPalette.value.text,
}))

// 响应式左右页边距（手机 20px，平板/桌面居中舒适列宽）
const pagePadX = computed(() => {
  const w = vpWidth.value || 390
  if (w <= 640) return 20
  const maxInner = Math.min(prefs.maxWidth, w - 64)
  return Math.max(24, Math.floor((w - maxInner) / 2))
})

const pagedColumnsStyle = computed(() => {
  const w = vpWidth.value || 390
  const pad = pagePadX.value
  const colW = Math.max(200, w - pad * 2)
  const translate = -(currentPage.value * w) + dragOffsetX.value + chapterSlideX.value
  return {
    width: `${w}px`,
    paddingLeft: `${pad}px`,
    paddingRight: `${pad}px`,
    columnWidth: `${colW}px`,
    columnGap: `${pad * 2}px`,
    columnFill: 'auto' as const,
    opacity: chapterOpacity.value,
    transform: `translate3d(${translate}px, 0, 0)`,
    transition:
      isSwiping.value || disableTransition.value
        ? 'none'
        : 'transform 0.24s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.18s ease-out',
  }
})

function setPref(key: 'mode' | 'paper' | 'eyeFilter' | 'fontSize' | 'lineHeight' | 'maxWidth', val: any) {
  const oldRatio = totalPages.value > 1 ? currentPage.value / (totalPages.value - 1) : 0
  if (key === 'paper' && val !== 'ink') lastDayPaper = val
  ;(prefs as any)[key] = val
  localStorage.setItem('vamos-novel-prefs', JSON.stringify(prefs))

  // 仅切换纸色/日夜间/柔光滤镜不影响排版分页，无需重算页码
  if (prefs.mode === 'paged' && key !== 'paper' && key !== 'eyeFilter') {
    disableTransition.value = true
    nextTick(() => {
      recalcPages(oldRatio)
      requestAnimationFrame(() => {
        disableTransition.value = false
      })
    })
  }
}

function changeFontSize(delta: number) {
  setPref('fontSize', Math.max(15, Math.min(28, prefs.fontSize + delta)))
}

function toggleReaderNight() {
  if (prefs.paper === 'ink') {
    setPref('paper', lastDayPaper || 'xuan')
  } else {
    lastDayPaper = prefs.paper
    setPref('paper', 'ink')
  }
}

const paragraphs = computed(() => {
  if (!chapter.value?.content) return []
  return chapter.value.content
    .split(/\n+/)
    .map((s) => s.trim())
    .filter(Boolean)
})

const filteredCatalog = computed(() => {
  const list = catReversed.value ? [...allChapters.value].reverse() : allChapters.value
  const q = catQuery.value.trim().toLowerCase()
  if (!q) return list
  return list.filter((c) => c.title.toLowerCase().includes(q))
})

let toastTimer: number | undefined
function flashToast(msg: string) {
  edgeToast.value = msg
  window.clearTimeout(toastTimer)
  toastTimer = window.setTimeout(() => {
    edgeToast.value = ''
  }, 1600)
}

function recalcPages(preserveRatio?: number) {
  if (prefs.mode !== 'paged' || !viewportRef.value || !contentRef.value) return
  const w = viewportRef.value.clientWidth
  if (w <= 0) return
  vpWidth.value = w

  // 使用末尾零宽锚点精准定位总页数，跨 iOS Safari / Android Chrome 无误差
  let pages = 1
  if (endMarkerRef.value) {
    const markerLeft = endMarkerRef.value.offsetLeft
    pages = Math.max(1, Math.floor(markerLeft / w) + 1)
  } else {
    pages = Math.max(1, Math.ceil((contentRef.value.scrollWidth - pagePadX.value * 0.5) / w))
  }
  totalPages.value = pages

  if (typeof preserveRatio === 'number') {
    currentPage.value = Math.min(pages - 1, Math.max(0, Math.round(preserveRatio * (pages - 1))))
  } else if (pendingPageTarget === 'last') {
    currentPage.value = Math.max(0, pages - 1)
  } else if (typeof pendingPageTarget === 'number') {
    currentPage.value = Math.min(pages - 1, Math.max(0, pendingPageTarget))
  } else {
    currentPage.value = 0
  }
  pendingPageTarget = 'first'
}

let saveProgressTimer: number | undefined
function scheduleSaveProgress(chIdx: number, pageIdx: number) {
  window.clearTimeout(saveProgressTimer)
  saveProgressTimer = window.setTimeout(() => {
    api.novelSaveProgress(bookId.value, chIdx, pageIdx).catch(() => {})
  }, 600)
}

function nextPage() {
  if (!chapter.value || loading.value) return
  if (currentPage.value < totalPages.value - 1) {
    currentPage.value += 1
    scheduleSaveProgress(chapter.value.chapter_index, currentPage.value)
  } else if (chapter.value.has_next) {
    goChapter(chapter.value.chapter_index + 1, 'first', 'next')
  } else {
    flashToast('已是最新一章末页')
  }
}

function prevPage() {
  if (!chapter.value || loading.value) return
  if (currentPage.value > 0) {
    currentPage.value -= 1
    scheduleSaveProgress(chapter.value.chapter_index, currentPage.value)
  } else if (chapter.value.has_prev) {
    goChapter(chapter.value.chapter_index - 1, 'last', 'prev')
  } else {
    flashToast('已是第一章首页')
  }
}

// ==================== 触摸滑动与三区点击（番茄 App 手感） ====================
let touchStartX = 0
let touchStartY = 0
let touchMoved = false
let suppressClickUntil = 0

function onTouchStart(e: TouchEvent) {
  if (menuOpen.value || showTapHint.value || e.touches.length !== 1) return
  touchStartX = e.touches[0].clientX
  touchStartY = e.touches[0].clientY
  touchMoved = false
  isSwiping.value = false
  dragOffsetX.value = 0
}

function onTouchMove(e: TouchEvent) {
  if (menuOpen.value || showTapHint.value || e.touches.length !== 1) return
  const dx = e.touches[0].clientX - touchStartX
  const dy = e.touches[0].clientY - touchStartY
  if (!isSwiping.value && Math.abs(dx) > 12 && Math.abs(dx) > Math.abs(dy) * 1.2) {
    isSwiping.value = true
    touchMoved = true
  }
  if (isSwiping.value) {
    e.preventDefault()
    // 边缘微阻尼
    if ((currentPage.value === 0 && dx > 0) || (currentPage.value >= totalPages.value - 1 && dx < 0)) {
      dragOffsetX.value = dx * 0.32
    } else {
      dragOffsetX.value = dx
    }
  }
}

function onTouchEnd(e: TouchEvent) {
  if (!isSwiping.value) return
  const dx = dragOffsetX.value
  const crossingNext = dx < -42 && currentPage.value >= totalPages.value - 1 && Boolean(chapter.value?.has_next)
  const crossingPrev = dx > 42 && currentPage.value <= 0 && Boolean(chapter.value?.has_prev)
  isSwiping.value = false
  if (crossingNext || crossingPrev) {
    disableTransition.value = true
  }
  dragOffsetX.value = 0
  if (touchMoved) {
    suppressClickUntil = Date.now() + 350
    if (dx < -42) {
      nextPage()
    } else if (dx > 42) {
      prevPage()
    }
  }
}

function onViewportClick(e: MouseEvent) {
  if (Date.now() < suppressClickUntil || showTapHint.value) return

  // 若菜单已打开，轻触正文区任意位置先收起菜单
  if (menuOpen.value) {
    menuOpen.value = false
    panelTab.value = ''
    return
  }

  const rect = viewportRef.value?.getBoundingClientRect()
  if (!rect || rect.width <= 0) return
  const ratioX = (e.clientX - rect.left) / rect.width

  if (ratioX < 0.3) {
    prevPage()
  } else if (ratioX > 0.7) {
    nextPage()
  } else {
    menuOpen.value = true
    panelTab.value = ''
  }
}

function dismissTapHint() {
  showTapHint.value = false
  localStorage.setItem('vamos-reader-tap-hint', '1')
}

function onChapterSliderChange(e: Event) {
  const idx = Number((e.target as HTMLInputElement).value)
  if (idx && idx !== chapter.value?.chapter_index) {
    goChapter(idx, 'first')
    menuOpen.value = false
  }
}

function cacheKey(bid: string, idx: number) {
  return `${bid}:${idx}`
}

function prefetchAdjacent(bid: string, ch: NovelChapterDetail) {
  const targets: number[] = []
  if (ch.has_next) targets.push(ch.chapter_index + 1)
  if (ch.has_prev) targets.push(ch.chapter_index - 1)
  for (const t of targets) {
    const k = cacheKey(bid, t)
    if (!chapterCache.has(k)) {
      api
        .novelChapterContent(bid, t)
        .then((data) => {
          if (bookId.value !== bid) return
          chapterCache.set(k, data)
          if (chapterCache.size > 10) {
            const firstKey = chapterCache.keys().next().value
            if (firstKey) chapterCache.delete(firstKey)
          }
        })
        .catch(() => {})
    }
  }
}

async function loadChapter(idx: number) {
  const bid = bookId.value
  const seq = ++loadSeq
  const dir = pendingTransitionDir
  pendingTransitionDir = 'none'

  const cached = chapterCache.get(cacheKey(bid, idx))
  const isFirstLoad = !chapter.value

  // 仅首次进入阅读页显示加载占位；翻页切章时保留当前页直至新章就绪，避免白屏跳动
  if (!cached && isFirstLoad) {
    loading.value = true
  }

  let data: NovelChapterDetail | null = null
  try {
    data = cached || (await api.novelChapterContent(bid, idx))
    if (seq !== loadSeq) return
    chapterCache.set(cacheKey(bid, idx), data)
  } finally {
    if (seq === loadSeq) {
      loading.value = false
    }
  }

  if (!data) return

  if (prefs.mode === 'scroll') {
    chapter.value = data
    document.title = `${data.title} · ${data.book_title}`
    window.scrollTo({ top: 0, behavior: 'instant' as ScrollBehavior })
    api.novelSaveProgress(bid, idx, 0).catch(() => {})
    prefetchAdjacent(bid, data)
    return
  }

  // 分页模式：关闭过渡动画原地排版并定位页码，随后以与普通翻页一致的手感平滑滑入
  disableTransition.value = true
  dragOffsetX.value = 0
  chapter.value = data
  document.title = `${data.title} · ${data.book_title}`

  await nextTick()
  if (seq !== loadSeq) return
  recalcPages()

  const w = vpWidth.value || viewportRef.value?.clientWidth || 390
  if (dir === 'next') {
    chapterSlideX.value = Math.round(w * 0.28)
    chapterOpacity.value = 0.2
  } else if (dir === 'prev') {
    chapterSlideX.value = -Math.round(w * 0.28)
    chapterOpacity.value = 0.2
  } else {
    chapterSlideX.value = 0
    chapterOpacity.value = 1
  }

  await nextTick()
  if (seq !== loadSeq) return
  void contentRef.value?.offsetWidth
  requestAnimationFrame(() => {
    if (seq !== loadSeq) return
    disableTransition.value = false
    chapterSlideX.value = 0
    chapterOpacity.value = 1
  })

  api.novelSaveProgress(bid, idx, currentPage.value).catch(() => {})
  prefetchAdjacent(bid, data)
}

function goChapter(
  idx: number,
  pageTarget: 'first' | 'last' | number = 'first',
  dir: 'next' | 'prev' | 'none' = 'none'
) {
  pendingPageTarget = pageTarget
  pendingTransitionDir = dir
  router.replace(`/novel/read/${bookId.value}/${idx}`)
}

function goBookDetail() {
  const detailPath = `/novel/book/${bookId.value}`
  const backPath = String(window.history.state?.back || '')
  if (backPath === detailPath || backPath.startsWith(`${detailPath}?`)) {
    router.back()
  } else {
    router.replace(detailPath)
  }
}

async function openCatalog() {
  catalogOpen.value = true
  if (allChapters.value.length === 0) {
    allChapters.value = await api.novelChapters(bookId.value)
  }
  await nextTick()
  const activeBtn = catalogListRef.value?.querySelector(
    `[data-ch-idx="${chapter.value?.chapter_index}"]`
  ) as HTMLElement | null
  activeBtn?.scrollIntoView({ block: 'center' })
}

function onKeydown(e: KeyboardEvent) {
  if (!chapter.value || catalogOpen.value) return
  if (prefs.mode === 'paged') {
    if (e.key === 'ArrowLeft') {
      e.preventDefault()
      prevPage()
    } else if (e.key === 'ArrowRight' || e.key === ' ') {
      e.preventDefault()
      nextPage()
    } else if (e.key === 'Escape' && menuOpen.value) {
      menuOpen.value = false
    }
    return
  }
  if (e.key === 'ArrowLeft' && chapter.value.has_prev) {
    goChapter(chapter.value.chapter_index - 1, 'first')
  } else if (e.key === 'ArrowRight' && chapter.value.has_next) {
    goChapter(chapter.value.chapter_index + 1, 'first')
  }
}

function tickClock() {
  const now = new Date()
  clock.value = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(2, '0')}`
}

let resizeObserver: ResizeObserver | null = null
let clockTimer: number | undefined

// 纸色 / 日夜间切换：仅同步原生状态栏配色，绝不重置当前页码
watch(
  () => prefs.paper,
  () => {
    if (prefs.mode === 'paged') {
      syncStatusBar(currentPalette.value.bg, prefs.paper === 'ink')
    }
  }
)

watch(
  () => prefs.mode,
  (m) => {
    document.body.style.overflow = m === 'paged' ? 'hidden' : ''
    setNativeReaderMode(m === 'paged')
    if (m === 'paged') {
      syncStatusBar(currentPalette.value.bg, prefs.paper === 'ink')
      window.__vamosNativeKey = (dir: 'next' | 'prev') => {
        if (menuOpen.value || catalogOpen.value) return
        if (dir === 'next') nextPage()
        else prevPage()
      }
      if (!localStorage.getItem('vamos-reader-tap-hint')) {
        showTapHint.value = true
      }
      nextTick(() => {
        if (viewportRef.value && !resizeObserver) {
          resizeObserver = new ResizeObserver(() => {
            const ratio = totalPages.value > 1 ? currentPage.value / (totalPages.value - 1) : 0
            disableTransition.value = true
            recalcPages(ratio)
            requestAnimationFrame(() => {
              disableTransition.value = false
            })
          })
          resizeObserver.observe(viewportRef.value)
        }
        recalcPages()
      })
    } else {
      delete window.__vamosNativeKey
      syncStatusBar(activeTheme.value.bg, activeTheme.value.mode === 'dark')
      resizeObserver?.disconnect()
      resizeObserver = null
    }
  },
  { immediate: true }
)

let isInitialRouteLoad = true

watch(
  () => [route.params.bookId, route.params.chapter],
  async ([bid, ch], oldVal) => {
    if (!bid) return
    if (oldVal && oldVal[0] && oldVal[0] !== bid) {
      chapterCache.clear()
      chapter.value = null
    }
    if (ch) {
      const targetIdx = Number(ch)
      if (isInitialRouteLoad) {
        const prog = await api.novelGetProgress(String(bid)).catch(() => null)
        if (prog && prog.chapter_index === targetIdx && prog.char_offset > 0 && prog.char_offset < 200) {
          pendingPageTarget = prog.char_offset
        }
      }
      isInitialRouteLoad = false
      await loadChapter(targetIdx)
    } else {
      isInitialRouteLoad = false
      const prog = await api.novelGetProgress(String(bid)).catch(() => null)
      if (prog && prog.char_offset && prog.char_offset > 0 && prog.char_offset < 200) {
        pendingPageTarget = prog.char_offset
      }
      await loadChapter(prog?.chapter_index || 1)
    }
  },
  { immediate: true }
)

onMounted(() => {
  tickClock()
  clockTimer = window.setInterval(tickClock, 15000)
  window.addEventListener('keydown', onKeydown)
})

onUnmounted(() => {
  document.body.style.overflow = ''
  setNativeReaderMode(false)
  delete window.__vamosNativeKey
  syncStatusBar(activeTheme.value.bg, activeTheme.value.mode === 'dark')
  window.removeEventListener('keydown', onKeydown)
  if (clockTimer) window.clearInterval(clockTimer)
  resizeObserver?.disconnect()
})
</script>

<style scoped>
.bar-top-enter-active,
.bar-top-leave-active,
.bar-bottom-enter-active,
.bar-bottom-leave-active {
  transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.2s ease;
}
.bar-top-enter-from,
.bar-top-leave-to {
  transform: translateY(-100%);
  opacity: 0;
}
.bar-bottom-enter-from,
.bar-bottom-leave-to {
  transform: translateY(100%);
  opacity: 0;
}
.toast-fade-enter-active,
.toast-fade-leave-active {
  transition: opacity 0.2s ease;
}
.toast-fade-enter-from,
.toast-fade-leave-to {
  opacity: 0;
}
</style>
