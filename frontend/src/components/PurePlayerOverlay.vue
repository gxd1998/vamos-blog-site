<template>
  <Teleport to="body">
    <Transition name="pure-fade">
      <div
        v-if="state.pureOpen && state.currentTrack"
        @mousemove="onUserActivity"
        @mousedown="onUserActivity"
        @touchstart.passive="onUserActivity"
        @wheel.passive="onUserActivity"
        class="fixed inset-0 z-50 flex flex-col overflow-hidden select-none transition-colors duration-700"
        :class="isMvMode ? 'pure-mv-theme text-[#f3eee5]' : 'pure-ink-theme text-[var(--ink-primary)]'"
      >
        <!-- ==================== 背景层：水墨动态画卷（歌词模式）/ 墨夜影院（MV 模式） ==================== -->
        <div class="absolute inset-0 pointer-events-none overflow-hidden">
          <!-- 1. 宣纸细纹底（仅歌词模式） -->
          <div v-if="!isMvMode" class="absolute inset-0 pure-paper-grain" />

          <!-- 2. 封面极淡墨韵渗染（若有封面，做低饱和水墨化晕染） -->
          <img
            v-if="state.currentTrack.cover_url"
            :src="state.currentTrack.cover_url"
            alt=""
            class="w-full h-full object-cover scale-125 blur-[80px] transition-opacity duration-1000"
            :class="isMvMode ? 'opacity-20' : 'opacity-[0.11] dark:opacity-[0.16] saturate-50'"
          />

          <!-- 3. 实时水墨晕染 Canvas（墨云流转 + 词落生墨涟漪 + 细雨丝） -->
          <canvas
            ref="inkCanvasRef"
            class="absolute inset-0 w-full h-full transition-opacity duration-700"
            :class="isMvMode ? 'opacity-25' : 'opacity-90'"
          />

          <!-- 4. SVG 远山青黛、残阳朱印与漂移烟云（仅歌词模式完整展示） -->
          <div
            class="absolute inset-0 transition-opacity duration-700"
            :class="isMvMode ? 'opacity-0' : 'opacity-100'"
          >
            <!-- 右上角：朱砂素月与飞鸿 -->
            <svg
              class="absolute top-0 right-0 w-[560px] max-w-[85vw] h-[320px] opacity-[0.38] dark:opacity-[0.28]"
              viewBox="0 0 640 360"
              fill="none"
            >
              <defs>
                <radialGradient id="pure-sun-wash" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stop-color="var(--seal-red)" stop-opacity="0.30" />
                  <stop offset="62%" stop-color="var(--seal-red)" stop-opacity="0.10" />
                  <stop offset="100%" stop-color="var(--seal-red)" stop-opacity="0" />
                </radialGradient>
              </defs>
              <circle cx="475" cy="105" r="78" fill="url(#pure-sun-wash)" class="pure-sun-breath" />
              <circle cx="475" cy="105" r="34" fill="var(--seal-red)" opacity="0.16" />
              <!-- 远空飞鸿 -->
              <g class="ink-birds text-[var(--ink-primary)]" stroke="currentColor" stroke-linecap="round" fill="none">
                <path d="M352 104 Q360 96 368 103 Q376 96 384 105" stroke-width="1.5" opacity="0.55" />
                <path d="M398 86 Q404 80 410 85 Q416 80 422 87" stroke-width="1.25" opacity="0.45" />
                <path d="M320 124 Q326 119 332 123 Q338 119 344 125" stroke-width="1.1" opacity="0.36" />
              </g>
            </svg>

            <!-- 底部全幅三层流动水墨远山 + 云雾带 -->
            <svg
              class="absolute bottom-0 inset-x-0 w-full h-[38vh] min-h-[220px] max-h-[380px]"
              viewBox="0 0 1440 360"
              preserveAspectRatio="none"
              fill="none"
            >
              <defs>
                <linearGradient id="pure-mtn-far" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="var(--celadon)" stop-opacity="0.22" />
                  <stop offset="100%" stop-color="var(--celadon)" stop-opacity="0.02" />
                </linearGradient>
                <linearGradient id="pure-mtn-mid" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="var(--ink-primary)" stop-opacity="0.16" />
                  <stop offset="100%" stop-color="var(--ink-primary)" stop-opacity="0.02" />
                </linearGradient>
                <linearGradient id="pure-mtn-near" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stop-color="var(--ink-primary)" stop-opacity="0.24" />
                  <stop offset="100%" stop-color="var(--ink-primary)" stop-opacity="0.06" />
                </linearGradient>
                <filter id="pure-mist-blur" x="-20%" y="-20%" width="140%" height="140%">
                  <feGaussianBlur stdDeviation="24" />
                </filter>
              </defs>

              <!-- 远岫（青黛） -->
              <path
                class="pure-mtn-drift-slow"
                d="M-40 245 C110 155, 240 135, 380 185 C530 238, 640 112, 810 148 C960 180, 1080 105, 1250 155 C1350 182, 1410 150, 1480 175 L1480 360 L-40 360 Z"
                fill="url(#pure-mtn-far)"
              />

              <!-- 山间流云雾带 -->
              <ellipse
                cx="420"
                cy="230"
                rx="380"
                ry="34"
                fill="var(--bg-paper)"
                filter="url(#pure-mist-blur)"
                class="ink-mist"
              />
              <ellipse
                cx="1060"
                cy="210"
                rx="360"
                ry="32"
                fill="var(--bg-paper)"
                filter="url(#pure-mist-blur)"
                class="ink-mist-slow"
              />

              <!-- 中峰（松烟） -->
              <path
                class="pure-mtn-drift"
                d="M-40 292 C140 225, 285 250, 440 198 C590 148, 725 230, 880 182 C1030 136, 1185 215, 1340 172 C1400 156, 1445 170, 1480 190 L1480 360 L-40 360 Z"
                fill="url(#pure-mtn-mid)"
              />

              <!-- 近坡淡墨 -->
              <path
                d="M-40 320 C220 278, 430 318, 690 282 C960 246, 1190 296, 1480 264 L1480 360 L-40 360 Z"
                fill="url(#pure-mtn-near)"
              />
            </svg>

            <!-- 宣纸画卷装裱细墨框（桌面端） -->
            <div
              class="hidden sm:block absolute inset-4 rounded-sm border pointer-events-none"
              style="border-color: var(--line-hair);"
            />
          </div>
        </div>

        <!-- ==================== 顶部画卷眉栏 ==================== -->
        <header class="relative z-20 px-5 sm:px-10 pt-5 sm:pt-7 pb-2 flex items-center justify-between gap-3">
          <!-- 左：曲名 + 印章标 -->
          <div class="min-w-0 flex items-center gap-3 flex-1">
            <div
              @click="handleTogglePlay"
              title="点击播放 / 暂停"
              class="w-10 h-10 rounded-full overflow-hidden shrink-0 flex items-center justify-center cursor-pointer vinyl-rotating shadow-md"
              :class="{ 'vinyl-paused': !state.isPlaying }"
              :style="
                isMvMode
                  ? 'border: 1.5px solid rgba(255,255,255,0.2); background: #1e1c1a;'
                  : 'border: 1.5px solid var(--line-strong); background: linear-gradient(135deg, #27444c, #3d2c28);'
              "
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
              <div class="font-serif-cn text-sm sm:text-base font-bold tracking-[0.08em] truncate">
                {{ state.currentTrack.title }}
              </div>
              <div
                class="text-xs truncate"
                :style="{ color: isMvMode ? 'rgba(243,238,229,0.58)' : 'var(--ink-muted)' }"
              >
                {{ state.currentTrack.artist }}<span v-if="state.currentTrack.album"> · {{ state.currentTrack.album }}</span>
              </div>
            </div>
          </div>

          <!-- 中：词卷 / 影·MV 模式切换（5秒无操作自动隐藏） -->
          <div
            class="flex items-center gap-1 p-1 rounded-sm border backdrop-blur-md shrink-0 transition-all duration-500"
            :class="controlsVisible ? 'opacity-100 translate-y-0' : 'opacity-0 -translate-y-2 pointer-events-none'"
            :style="
              isMvMode
                ? 'border-color: rgba(255,255,255,0.14); background: rgba(255,255,255,0.06);'
                : 'border-color: var(--line-strong); background: var(--bg-card);'
            "
          >
            <button
              type="button"
              @click="switchTab('lyric')"
              class="px-3.5 py-1 rounded-sm text-xs font-serif-cn tracking-[0.14em] transition cursor-pointer"
              :class="state.pureTab === 'lyric' ? 'ink-seal font-semibold' : ''"
              :style="
                state.pureTab !== 'lyric'
                  ? { color: isMvMode ? 'rgba(255,255,255,0.68)' : 'var(--ink-secondary)' }
                  : undefined
              "
            >
              词 卷
            </button>
            <button
              v-if="hasMv"
              type="button"
              @click="switchTab('mv')"
              class="px-3.5 py-1 rounded-sm text-xs font-serif-cn tracking-[0.12em] transition cursor-pointer flex items-center gap-1"
              :class="state.pureTab === 'mv' ? 'ink-seal font-semibold' : ''"
              :style="
                state.pureTab !== 'mv'
                  ? { color: isMvMode ? 'rgba(255,255,255,0.68)' : 'var(--ink-secondary)' }
                  : undefined
              "
            >
              <Film class="w-3.5 h-3.5" />
              影 · MV
            </button>
            <button
              v-else-if="isAdmin"
              type="button"
              @click="openMvBindModal"
              class="px-3 py-1 rounded-sm text-xs font-serif-cn transition cursor-pointer hover:opacity-100 opacity-75"
              :style="{ color: isMvMode ? '#e8c38a' : 'var(--celadon)' }"
              title="为当前曲目关联 MV 视频"
            >
              + 关联 MV
            </button>
          </div>

          <!-- 右：水墨动效开关 + 曲单 + 退出（5秒无操作自动隐藏） -->
          <div
            class="flex items-center justify-end gap-2 flex-1 transition-all duration-500"
            :class="controlsVisible ? 'opacity-100 translate-y-0' : 'opacity-0 -translate-y-2 pointer-events-none'"
          >
            <button
              v-if="!isMvMode"
              type="button"
              @click="inkFxOn = !inkFxOn"
              class="hidden md:inline-flex px-2.5 py-1.5 rounded-sm text-xs font-serif-cn border cursor-pointer transition"
              :style="{
                borderColor: inkFxOn ? 'var(--celadon)' : 'var(--line-hair)',
                color: inkFxOn ? 'var(--celadon)' : 'var(--ink-muted)',
                background: inkFxOn ? 'var(--celadon-soft)' : 'var(--bg-card)',
              }"
              title="切换水墨晕染动态背景"
            >
              {{ inkFxOn ? '墨韵 · 开' : '墨韵 · 静' }}
            </button>
            <button
              type="button"
              @click="drawerOpen = !drawerOpen"
              class="px-3 py-1.5 rounded-sm text-xs font-serif-cn border cursor-pointer flex items-center gap-1.5 transition"
              :style="
                isMvMode
                  ? 'border-color: rgba(255,255,255,0.16); background: rgba(255,255,255,0.06); color: rgba(255,255,255,0.84);'
                  : 'border-color: var(--line-strong); background: var(--bg-card); color: var(--ink-primary);'
              "
              title="曲目列表"
            >
              <ListMusic class="w-3.5 h-3.5" />
              <span class="hidden sm:inline">曲单</span>
            </button>
            <button
              type="button"
              @click="handleClose"
              class="w-8 h-8 rounded-sm border flex items-center justify-center cursor-pointer transition"
              :style="
                isMvMode
                  ? 'border-color: rgba(255,255,255,0.16); background: rgba(255,255,255,0.06); color: rgba(255,255,255,0.84);'
                  : 'border-color: var(--line-strong); background: var(--bg-card); color: var(--ink-primary);'
              "
              title="合卷退出 (ESC)"
              aria-label="退出纯享"
            >
              <X class="w-4 h-4" />
            </button>
          </div>
        </header>

        <!-- ==================== 中央画卷舞台 ==================== -->
        <main class="relative z-10 flex-1 min-h-0 flex items-center justify-center px-4 sm:px-10 overflow-hidden">
          <!-- 模式 A：宣纸水墨词卷 -->
          <div
            v-if="!isMvMode"
            class="w-full max-w-6xl h-full flex items-center justify-center relative"
          >
            <!-- 左侧东方竖排落款 + 朱砂方印（桌面端） -->
            <aside
              class="hidden lg:flex flex-col items-center justify-center gap-4 w-24 shrink-0 self-center select-none pr-4"
            >
              <div class="w-[1px] h-10" style="background: var(--line-strong);" />
              <div
                class="writing-vertical font-serif-cn text-base font-bold tracking-[0.28em] max-h-[260px] overflow-hidden"
                style="color: var(--ink-primary);"
              >
                {{ state.currentTrack.title.slice(0, 14) }}
              </div>
              <div
                class="writing-vertical font-serif-cn text-xs tracking-[0.22em] max-h-[140px] overflow-hidden"
                style="color: var(--ink-muted);"
              >
                {{ state.currentTrack.artist.slice(0, 10) }}
              </div>
              <!-- 朱砂闲章 -->
              <div
                class="w-7 h-7 rounded-[2px] ink-seal flex items-center justify-center font-serif-cn text-[11px] font-bold mt-1"
                :title="activePlaylistName"
              >
                {{ activePlaylistSeal }}
              </div>
            </aside>

            <!-- 中央居中滚动词卷 -->
            <div class="flex-1 min-w-0 max-w-3xl h-full flex flex-col items-center justify-center">
              <div
                v-if="state.lyrics.length > 0"
                ref="pureLyricRef"
                class="w-full h-full overflow-y-auto pure-lyric-mask py-[34vh] space-y-6 text-center px-3 sm:px-6"
              >
                <div
                  v-for="(line, i) in state.lyrics"
                  :key="`${line.time}-${i}`"
                  :data-pure-lyric-idx="i"
                  @click="handleSeek(line.time)"
                  class="cursor-pointer transition-all duration-500 px-3 py-1.5 rounded-sm relative"
                  :class="
                    i === activeLyricIndex
                      ? 'opacity-100 scale-[1.03]'
                      : Math.abs(i - activeLyricIndex) <= 2
                        ? 'opacity-52 hover:opacity-85'
                        : 'opacity-26 hover:opacity-68'
                  "
                >
                  <div class="inline-flex items-center justify-center gap-2.5 max-w-full">
                    <span
                      v-if="i === activeLyricIndex"
                      class="w-2 h-2 rounded-full shrink-0 pure-seal-pulse"
                      style="background: var(--seal-red);"
                    />
                    <span
                      class="font-serif-cn leading-snug tracking-[0.06em] transition-all duration-500"
                      :class="
                        i === activeLyricIndex
                          ? 'text-2xl sm:text-3xl md:text-[35px] font-bold text-[var(--ink-primary)]'
                          : 'text-base sm:text-lg md:text-xl text-[var(--ink-secondary)]'
                      "
                    >
                      {{ splitLyric(line.text).main }}
                    </span>
                  </div>
                  <div
                    v-if="splitLyric(line.text).trans"
                    class="font-serif-cn mt-2 tracking-[0.08em] transition-all duration-500"
                    :class="
                      i === activeLyricIndex
                        ? 'text-sm sm:text-base md:text-lg font-medium text-[var(--celadon)]'
                        : 'text-xs sm:text-sm text-[var(--ink-muted)]'
                    "
                  >
                    {{ splitLyric(line.text).trans }}
                  </div>
                </div>
              </div>

              <!-- 无歌词时：水墨涟漪黑胶留声视觉 -->
              <div v-else class="flex flex-col items-center justify-center space-y-7 text-center">
                <div class="relative flex items-center justify-center">
                  <!-- 水墨扩散外环 -->
                  <span
                    class="absolute w-72 h-72 sm:w-80 sm:h-80 rounded-full border pointer-events-none"
                    :class="state.isPlaying ? 'pure-ripple-ring' : 'opacity-25'"
                    style="border-color: var(--celadon);"
                  />
                  <span
                    class="absolute w-64 h-64 sm:w-72 sm:h-72 rounded-full border pointer-events-none"
                    :class="state.isPlaying ? 'pure-ripple-ring-delay' : 'opacity-20'"
                    style="border-color: var(--seal-red);"
                  />

                  <div
                    @click="handleTogglePlay"
                    class="relative z-10 w-56 h-56 sm:w-64 sm:h-64 rounded-full p-2.5 shadow-2xl cursor-pointer flex items-center justify-center"
                    style="background: var(--bg-card-solid); border: 1.5px solid var(--line-strong);"
                  >
                    <div
                      class="w-full h-full rounded-full flex items-center justify-center vinyl-rotating"
                      :class="{ 'vinyl-paused': !state.isPlaying }"
                      style="background: repeating-radial-gradient(circle at center, #1b1916 0px, #1b1916 2px, #2a2621 3px, #1b1916 5px);"
                    >
                      <div
                        class="w-28 h-28 sm:w-32 sm:h-32 rounded-full overflow-hidden flex items-center justify-center shadow-xl"
                        style="border: 3px solid #141311; background: linear-gradient(135deg, var(--celadon), #2b3f42);"
                      >
                        <img
                          v-if="state.currentTrack.cover_url"
                          :src="state.currentTrack.cover_url"
                          :alt="state.currentTrack.title"
                          class="w-full h-full object-cover"
                        />
                        <span v-else class="font-serif-cn text-2xl font-bold tracking-widest text-[#f3ece0]">
                          {{ state.currentTrack.title.slice(0, 2) }}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
                <div class="space-y-1.5">
                  <p class="font-serif-cn text-lg tracking-[0.14em]" style="color: var(--ink-primary);">
                    「此时无声胜有声，静听曲中意。」
                  </p>
                  <p class="text-xs font-serif-cn" style="color: var(--ink-muted);">
                    当前曲目暂无同步歌词 · 墨随音动
                  </p>
                </div>
              </div>
            </div>

            <!-- 右侧对称留白 + 极简水墨声韵柱（桌面端） -->
            <aside class="hidden lg:flex flex-col items-center justify-center gap-3 w-24 shrink-0 pl-4 opacity-70">
              <div class="flex items-end gap-1 h-12">
                <span
                  v-for="b in 5"
                  :key="b"
                  class="w-[2.5px] rounded-full pure-eq-bar"
                  :class="{ 'pure-eq-paused': !state.isPlaying }"
                  :style="{
                    background: b === 3 ? 'var(--seal-red)' : 'var(--celadon)',
                    animationDelay: `${b * 0.17}s`,
                    height: `${14 + ((b * 9) % 24)}px`,
                  }"
                />
              </div>
              <div
                class="writing-vertical font-serif-cn text-[11px] tracking-[0.26em]"
                style="color: var(--ink-muted);"
              >
                {{ state.isPlaying ? '松烟听雨' : '墨韵小憩' }}
              </div>
            </aside>
          </div>

          <!-- 模式 B：墨夜影院 MV 播放 -->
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
                class="w-full max-h-[68vh] rounded-sm shadow-[0_24px_70px_rgba(0,0,0,0.75)] bg-black object-contain cursor-pointer border border-white/10"
              />

              <!-- MV 悬浮水墨字幕（可开关） -->
              <div
                v-if="showMvSubtitle && currentLyricText"
                class="absolute bottom-5 inset-x-4 flex justify-center pointer-events-none"
              >
                <div class="px-5 py-2 rounded-sm bg-[#121110]/75 border border-white/12 backdrop-blur-md text-center max-w-2xl">
                  <div class="font-serif-cn text-sm sm:text-base text-[#f6efe3] font-medium tracking-wide">
                    {{ splitLyric(currentLyricText).main }}
                  </div>
                  <div
                    v-if="splitLyric(currentLyricText).trans"
                    class="font-serif-cn text-xs text-[#8ec4b7] mt-0.5"
                  >
                    {{ splitLyric(currentLyricText).trans }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </main>

        <!-- ==================== 底部墨线播控条（5秒无操作自动隐藏） ==================== -->
        <footer
          class="relative z-20 px-5 sm:px-10 pt-2 pb-6 sm:pb-8 transition-all duration-500"
          :class="controlsVisible ? 'opacity-100 translate-y-0' : 'opacity-0 translate-y-3 pointer-events-none'"
        >
          <div class="max-w-4xl mx-auto space-y-3">
            <!-- 细墨线进度条 -->
            <div
              class="flex items-center gap-3 text-xs font-mono-num"
              :style="{ color: isMvMode ? 'rgba(243,238,229,0.6)' : 'var(--ink-muted)' }"
            >
              <span class="w-11">{{ formatDuration(state.currentTime) }}</span>
              <div class="relative flex-1 flex items-center h-5 group">
                <div
                  class="w-full h-[2.5px] group-hover:h-[4px] transition-all rounded-full overflow-hidden"
                  :style="{ background: isMvMode ? 'rgba(255,255,255,0.16)' : 'var(--line-hair)' }"
                >
                  <div
                    class="h-full rounded-full transition-all duration-150"
                    :style="{
                      width: `${progressPct}%`,
                      background: 'linear-gradient(90deg, var(--celadon), var(--seal-red))',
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

            <!-- 播控按钮行 -->
            <div class="flex items-center justify-between gap-3">
              <!-- 左：循环模式 + MV 字幕/全屏 -->
              <div class="flex items-center gap-2 flex-1">
                <button
                  type="button"
                  @click="cyclePlayMode"
                  class="px-2.5 py-1 rounded-sm border text-xs font-serif-cn cursor-pointer transition"
                  :style="
                    isMvMode
                      ? 'border-color: rgba(255,255,255,0.16); background: rgba(255,255,255,0.06); color: rgba(255,255,255,0.78);'
                      : 'border-color: var(--line-hair); background: var(--bg-card); color: var(--ink-secondary);'
                  "
                >
                  {{ modeText }}
                </button>
                <button
                  v-if="isMvMode && state.lyrics.length > 0"
                  type="button"
                  @click="showMvSubtitle = !showMvSubtitle"
                  class="px-2.5 py-1 rounded-sm border text-xs font-serif-cn cursor-pointer transition"
                  :style="
                    showMvSubtitle
                      ? 'border-color: var(--celadon); background: rgba(108,168,155,0.18); color: #9ad3c6;'
                      : 'border-color: rgba(255,255,255,0.16); background: rgba(255,255,255,0.06); color: rgba(255,255,255,0.55);'
                  "
                >
                  词
                </button>
                <button
                  v-if="isMvMode"
                  type="button"
                  @click="toggleNativeFullscreen"
                  class="hidden sm:inline-flex px-2.5 py-1 rounded-sm border border-white/16 bg-white/6 hover:bg-white/12 text-xs text-white/75 cursor-pointer items-center gap-1"
                  title="视频原生全屏"
                >
                  <Maximize2 class="w-3 h-3" />
                  全屏
                </button>
              </div>

              <!-- 中：上一曲 / 朱砂印播放 / 下一曲 -->
              <div class="flex items-center gap-4 sm:gap-5">
                <button
                  type="button"
                  @click="prevTrack"
                  class="w-10 h-10 rounded-full border flex items-center justify-center cursor-pointer transition"
                  :style="
                    isMvMode
                      ? 'border-color: rgba(255,255,255,0.18); background: rgba(255,255,255,0.06); color: #f5efe6;'
                      : 'border-color: var(--line-strong); background: var(--bg-card); color: var(--ink-primary);'
                  "
                  aria-label="上一曲"
                >
                  <SkipBack class="w-4 h-4" />
                </button>
                <button
                  type="button"
                  @click="handleTogglePlay"
                  class="w-13 h-13 rounded-full ink-seal flex items-center justify-center shadow-lg cursor-pointer transition hover:scale-105"
                  :aria-label="state.isPlaying ? '暂停' : '播放'"
                >
                  <Pause v-if="state.isPlaying" class="w-5 h-5" />
                  <Play v-else class="w-5 h-5 ml-0.5" />
                </button>
                <button
                  type="button"
                  @click="nextTrack"
                  class="w-10 h-10 rounded-full border flex items-center justify-center cursor-pointer transition"
                  :style="
                    isMvMode
                      ? 'border-color: rgba(255,255,255,0.18); background: rgba(255,255,255,0.06); color: #f5efe6;'
                      : 'border-color: var(--line-strong); background: var(--bg-card); color: var(--ink-primary);'
                  "
                  aria-label="下一曲"
                >
                  <SkipForward class="w-4 h-4" />
                </button>
              </div>

              <!-- 右：音量 -->
              <div
                class="flex items-center justify-end gap-2 flex-1"
                :style="{ color: isMvMode ? 'rgba(255,255,255,0.68)' : 'var(--ink-muted)' }"
              >
                <Volume2 class="w-4 h-4 shrink-0" />
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.02"
                  :value="state.volume"
                  @input="onVolumeInput"
                  class="w-20 sm:w-24 accent-[var(--seal-red)] cursor-pointer"
                />
              </div>
            </div>
          </div>
        </footer>

        <!-- ==================== 右侧滑出宣纸曲单抽屉 ==================== -->
        <Transition name="drawer-slide">
          <aside
            v-if="drawerOpen"
            class="absolute top-0 right-0 bottom-0 z-30 w-80 max-w-[86vw] backdrop-blur-xl border-l flex flex-col shadow-2xl"
            :style="
              isMvMode
                ? 'background: rgba(18, 17, 16, 0.94); border-color: rgba(255,255,255,0.12); color: #f3eee5;'
                : 'background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);'
            "
          >
            <div
              class="px-4 py-4 border-b flex items-center justify-between"
              :style="{ borderColor: isMvMode ? 'rgba(255,255,255,0.1)' : 'var(--line-hair)' }"
            >
              <div class="font-serif-cn text-sm font-bold tracking-[0.18em]">
                曲 目 清 单（{{ state.tracks.length }}）
              </div>
              <button
                type="button"
                @click="drawerOpen = false"
                class="opacity-65 hover:opacity-100 cursor-pointer"
              >
                <X class="w-4 h-4" />
              </button>
            </div>

            <!-- 歌单切换 -->
            <div
              v-if="state.playlists.length > 1"
              class="px-3 py-2.5 border-b flex gap-1.5 overflow-x-auto"
              :style="{ borderColor: isMvMode ? 'rgba(255,255,255,0.08)' : 'var(--line-hair)' }"
            >
              <button
                v-for="pl in state.playlists"
                :key="pl.id"
                type="button"
                @click="selectPlaylist(pl.id, false)"
                class="px-2.5 py-1 rounded-sm text-xs font-serif-cn whitespace-nowrap shrink-0 cursor-pointer transition border"
                :class="state.activePlaylistId === pl.id ? 'ink-seal border-transparent' : ''"
                :style="
                  state.activePlaylistId !== pl.id
                    ? isMvMode
                      ? 'border-color: rgba(255,255,255,0.14); color: rgba(255,255,255,0.7);'
                      : 'border-color: var(--line-hair); color: var(--ink-secondary);'
                    : undefined
                "
              >
                {{ pl.name }} ({{ pl.track_count ?? 0 }})
              </button>
            </div>

            <!-- 曲目列表 -->
            <div
              class="flex-1 overflow-y-auto divide-y px-2 py-1"
              :style="{ borderColor: isMvMode ? 'rgba(255,255,255,0.06)' : 'var(--line-hair)' }"
            >
              <div
                v-for="(t, i) in state.tracks"
                :key="t.id"
                @click="playTrack(t)"
                class="px-3 py-2.5 rounded-sm cursor-pointer flex items-center justify-between gap-2 transition"
                :style="
                  state.currentTrack?.id === t.id
                    ? 'background: var(--seal-red-soft); color: var(--seal-red);'
                    : undefined
                "
              >
                <div class="min-w-0 flex items-center gap-2.5">
                  <span
                    class="w-5 text-[11px] font-mono-num text-center shrink-0"
                    :style="{
                      color:
                        state.currentTrack?.id === t.id
                          ? 'var(--seal-red)'
                          : isMvMode
                            ? 'rgba(255,255,255,0.42)'
                            : 'var(--ink-muted)',
                    }"
                  >
                    {{ state.currentTrack?.id === t.id ? '♪' : String(i + 1).padStart(2, '0') }}
                  </span>
                  <div class="min-w-0">
                    <div class="font-serif-cn text-xs font-semibold truncate">{{ t.title }}</div>
                    <div
                      class="text-[11px] truncate"
                      :style="{ color: isMvMode ? 'rgba(255,255,255,0.48)' : 'var(--ink-muted)' }"
                    >
                      {{ t.artist }}
                    </div>
                  </div>
                </div>
                <div class="flex items-center gap-1 shrink-0">
                  <span
                    v-if="t.mv_url"
                    class="px-1.5 py-0.5 rounded-[2px] text-[10px] font-mono-num"
                    style="background: var(--seal-red-soft); color: var(--seal-red);"
                  >
                    MV
                  </span>
                  <span
                    v-if="t.lrc_url"
                    class="px-1.5 py-0.5 rounded-[2px] text-[10px] font-mono-num"
                    style="background: var(--celadon-soft); color: var(--celadon);"
                  >
                    词
                  </span>
                </div>
              </div>
            </div>
          </aside>
        </Transition>

        <!-- ==================== 管理员：纯享内快速关联 MV 弹窗 ==================== -->
        <div
          v-if="mvBindOpen"
          @click.self="mvBindOpen = false"
          class="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <div
            class="w-full max-w-md paper-card rounded-sm p-5 space-y-4 shadow-2xl"
            style="background: var(--bg-card-solid); border-color: var(--line-strong); color: var(--ink-primary);"
          >
            <div class="flex items-center justify-between">
              <h3 class="font-serif-cn text-base font-bold truncate">
                为《{{ state.currentTrack.title }}》关联 MV
              </h3>
              <button
                type="button"
                @click="mvBindOpen = false"
                class="opacity-60 hover:opacity-100 cursor-pointer"
              >
                <X class="w-4 h-4" />
              </button>
            </div>
            <div class="space-y-3 text-xs">
              <div>
                <label class="block mb-1.5" style="color: var(--ink-muted);">
                  方式一：上传本地 MV 视频（mp4 / webm / mov，≤150MB）
                </label>
                <input
                  type="file"
                  accept=".mp4,.webm,.mov,.m4v"
                  :disabled="mvBusy"
                  @change="onUploadMvFile"
                  class="w-full text-xs"
                />
              </div>
              <div class="border-t pt-3" style="border-color: var(--line-hair);">
                <label class="block mb-1.5" style="color: var(--ink-muted);">
                  方式二：填写视频直链 URL
                </label>
                <div class="flex gap-2">
                  <input
                    v-model="mvUrlInput"
                    type="text"
                    placeholder="https://... 或 /media/music/mv/xxx.mp4"
                    class="flex-1 px-3 py-1.5 rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
                    style="border-color: var(--line-strong);"
                  />
                  <button
                    type="button"
                    :disabled="mvBusy"
                    @click="onSaveMvUrl"
                    class="px-3.5 py-1.5 rounded-sm ink-seal font-serif-cn cursor-pointer disabled:opacity-50"
                  >
                    {{ mvBusy ? '保存中' : '保存' }}
                  </button>
                </div>
              </div>
              <p v-if="mvMsg" style="color: var(--seal-red);">{{ mvMsg }}</p>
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

const inkCanvasRef = ref<HTMLCanvasElement | null>(null)
const pureLyricRef = ref<HTMLElement | null>(null)
const mvVideoRef = ref<HTMLVideoElement | null>(null)
const drawerOpen = ref(false)
const showMvSubtitle = ref(true)
const inkFxOn = ref(true)
const isAdmin = ref(false)
const controlsVisible = ref(true)
let idleTimer: ReturnType<typeof setTimeout> | null = null

function clearIdleTimer() {
  if (idleTimer !== null) {
    clearTimeout(idleTimer)
    idleTimer = null
  }
}

function scheduleControlsHide() {
  clearIdleTimer()
  if (!state.pureOpen || drawerOpen.value || mvBindOpen.value) return
  idleTimer = setTimeout(() => {
    if (!drawerOpen.value && !mvBindOpen.value) {
      controlsVisible.value = false
    }
  }, 5000)
}

function onUserActivity() {
  if (!state.pureOpen) return
  controlsVisible.value = true
  scheduleControlsHide()
}

const mvBindOpen = ref(false)
const mvUrlInput = ref('')
const mvBusy = ref(false)
const mvMsg = ref('')

let pendingMvSeekTime: number | null = null
let pendingMvAutoPlay = true

const isMvMode = computed(() => state.pureTab === 'mv')
const hasMv = computed(() => Boolean(state.currentTrack?.mv_url))

const activePlaylistName = computed(
  () => state.playlists.find((p) => p.id === state.activePlaylistId)?.name || '听雨'
)
const activePlaylistSeal = computed(() => activePlaylistName.value.slice(0, 1) || '墨')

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

// ==================== 实时水墨晕染 Canvas 引擎 ====================
interface InkCloud {
  x: number
  y: number
  vx: number
  vy: number
  r: number
  baseAlpha: number
  phase: number
  tone: 'ink' | 'celadon' | 'seal'
}

interface InkDrop {
  x: number
  y: number
  r: number
  maxR: number
  alpha: number
  tone: 'ink' | 'celadon' | 'seal'
}

interface RainStreak {
  x: number
  y: number
  len: number
  vy: number
  alpha: number
}

let inkRaf = 0
let inkClouds: InkCloud[] = []
let inkDrops: InkDrop[] = []
let inkRains: RainStreak[] = []

function parseCssColorRgb(varName: string, fallback: [number, number, number]): [number, number, number] {
  const raw = getComputedStyle(document.documentElement).getPropertyValue(varName).trim()
  if (raw.startsWith('#')) {
    const hex = raw.slice(1)
    if (hex.length === 6) {
      return [
        parseInt(hex.slice(0, 2), 16),
        parseInt(hex.slice(2, 4), 16),
        parseInt(hex.slice(4, 6), 16),
      ]
    }
  }
  const m = raw.match(/rgba?\((\d+)[,\s]+(\d+)[,\s]+(\d+)/)
  if (m) return [Number(m[1]), Number(m[2]), Number(m[3])]
  return fallback
}

function initInkScene(w: number, h: number) {
  inkClouds = [
    { x: w * 0.16, y: h * 0.24, vx: 0.12, vy: 0.05, r: Math.max(w, h) * 0.28, baseAlpha: 0.11, phase: 0.3, tone: 'celadon' },
    { x: w * 0.82, y: h * 0.32, vx: -0.10, vy: 0.04, r: Math.max(w, h) * 0.26, baseAlpha: 0.10, phase: 1.8, tone: 'ink' },
    { x: w * 0.52, y: h * 0.72, vx: 0.08, vy: -0.05, r: Math.max(w, h) * 0.30, baseAlpha: 0.09, phase: 3.1, tone: 'celadon' },
    { x: w * 0.76, y: h * 0.18, vx: -0.07, vy: 0.06, r: Math.max(w, h) * 0.18, baseAlpha: 0.075, phase: 4.5, tone: 'seal' },
    { x: w * 0.24, y: h * 0.78, vx: 0.09, vy: -0.04, r: Math.max(w, h) * 0.22, baseAlpha: 0.09, phase: 5.2, tone: 'ink' },
  ]
  inkRains = Array.from({ length: 18 }, () => ({
    x: Math.random() * w,
    y: Math.random() * h,
    len: 26 + Math.random() * 44,
    vy: 1.2 + Math.random() * 1.6,
    alpha: 0.06 + Math.random() * 0.09,
  }))
}

function spawnLyricInkDrop() {
  const canvas = inkCanvasRef.value
  if (!canvas || !inkFxOn.value || isMvMode.value) return
  const w = canvas.clientWidth || window.innerWidth
  const h = canvas.clientHeight || window.innerHeight
  const tones: ('ink' | 'celadon' | 'seal')[] = ['celadon', 'ink', 'celadon', 'seal']
  inkDrops.push({
    x: w * (0.2 + Math.random() * 0.6),
    y: h * (0.22 + Math.random() * 0.56),
    r: 18,
    maxR: Math.min(w, h) * (0.24 + Math.random() * 0.18),
    alpha: 0.14,
    tone: tones[Math.floor(Math.random() * tones.length)],
  })
  if (inkDrops.length > 6) inkDrops.shift()
}

function startInkLoop() {
  stopInkLoop()
  const canvas = inkCanvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  const resize = () => {
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    const w = canvas.clientWidth || window.innerWidth
    const h = canvas.clientHeight || window.innerHeight
    canvas.width = Math.floor(w * dpr)
    canvas.height = Math.floor(h * dpr)
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    if (inkClouds.length === 0) initInkScene(w, h)
  }
  resize()

  let tick = 0
  const draw = () => {
    inkRaf = requestAnimationFrame(draw)
    const w = canvas.clientWidth || window.innerWidth
    const h = canvas.clientHeight || window.innerHeight
    if (canvas.width !== Math.floor(w * Math.min(window.devicePixelRatio || 1, 2))) {
      resize()
    }
    ctx.clearRect(0, 0, w, h)
    if (!inkFxOn.value) return

    const playingScale = state.isPlaying ? 1 : 0.16
    tick += 0.008 * playingScale

    const rgbInk = parseCssColorRgb('--ink-primary', [28, 26, 23])
    const rgbCeladon = parseCssColorRgb('--celadon', [58, 104, 96])
    const rgbSeal = parseCssColorRgb('--seal-red', [181, 53, 38])
    const pickRgb = (tone: 'ink' | 'celadon' | 'seal') =>
      tone === 'celadon' ? rgbCeladon : tone === 'seal' ? rgbSeal : rgbInk

    // 1. 流动水墨烟云团
    for (const c of inkClouds) {
      c.x += c.vx * playingScale
      c.y += c.vy * playingScale
      if (c.x < -c.r * 0.4) c.x = w + c.r * 0.35
      if (c.x > w + c.r * 0.4) c.x = -c.r * 0.35
      if (c.y < -c.r * 0.4) c.y = h + c.r * 0.35
      if (c.y > h + c.r * 0.4) c.y = -c.r * 0.35

      const pulse = 1 + Math.sin(tick + c.phase) * 0.12
      const rad = c.r * pulse
      const [r, g, b] = pickRgb(c.tone)
      const grad = ctx.createRadialGradient(c.x, c.y, rad * 0.05, c.x, c.y, rad)
      grad.addColorStop(0, `rgba(${r},${g},${b},${c.baseAlpha})`)
      grad.addColorStop(0.55, `rgba(${r},${g},${b},${c.baseAlpha * 0.42})`)
      grad.addColorStop(1, `rgba(${r},${g},${b},0)`)
      ctx.fillStyle = grad
      ctx.beginPath()
      ctx.arc(c.x, c.y, rad, 0, Math.PI * 2)
      ctx.fill()
    }

    // 2. 词落生墨：随歌词切行缓缓晕开的墨滴涟漪
    for (let i = inkDrops.length - 1; i >= 0; i--) {
      const d = inkDrops[i]
      d.r += (1.1 + (d.maxR - d.r) * 0.015) * Math.max(0.35, playingScale)
      d.alpha *= 0.986
      if (d.alpha < 0.004 || d.r >= d.maxR) {
        inkDrops.splice(i, 1)
        continue
      }
      const [r, g, b] = pickRgb(d.tone)
      const grad = ctx.createRadialGradient(d.x, d.y, d.r * 0.15, d.x, d.y, d.r)
      grad.addColorStop(0, `rgba(${r},${g},${b},0)`)
      grad.addColorStop(0.68, `rgba(${r},${g},${b},${d.alpha})`)
      grad.addColorStop(0.88, `rgba(${r},${g},${b},${d.alpha * 0.5})`)
      grad.addColorStop(1, `rgba(${r},${g},${b},0)`)
      ctx.fillStyle = grad
      ctx.beginPath()
      ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2)
      ctx.fill()
    }

    // 3. 极淡听雨细丝（播放时斜落）
    if (state.isPlaying && !isMvMode.value) {
      const [cr, cg, cb] = rgbCeladon
      ctx.lineWidth = 1
      for (const s of inkRains) {
        s.y += s.vy
        s.x -= s.vy * 0.16
        if (s.y - s.len > h || s.x < -20) {
          s.y = -Math.random() * 120
          s.x = Math.random() * (w + 120)
        }
        const g = ctx.createLinearGradient(s.x, s.y - s.len, s.x - s.len * 0.16, s.y)
        g.addColorStop(0, `rgba(${cr},${cg},${cb},0)`)
        g.addColorStop(1, `rgba(${cr},${cg},${cb},${s.alpha})`)
        ctx.strokeStyle = g
        ctx.beginPath()
        ctx.moveTo(s.x, s.y - s.len)
        ctx.lineTo(s.x - s.len * 0.16, s.y)
        ctx.stroke()
      }
    }
  }
  inkRaf = requestAnimationFrame(draw)
}

function stopInkLoop() {
  if (inkRaf) {
    cancelAnimationFrame(inkRaf)
    inkRaf = 0
  }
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

watch(activeLyricIndex, async (newIdx, oldIdx) => {
  if (!state.pureOpen || state.pureTab !== 'lyric') return
  if (newIdx !== oldIdx && newIdx >= 0) {
    spawnLyricInkDrop()
  }
  await nextTick()
  scrollLyricToActive(false)
})

watch(
  () => [state.pureOpen, state.pureTab] as const,
  async ([open, tab], [wasOpen, prevTab]) => {
    if (open) {
      document.body.style.overflow = 'hidden'
      controlsVisible.value = true
      scheduleControlsHide()
      api.authMe().then((r) => (isAdmin.value = r.authenticated)).catch(() => {})
      await nextTick()
      startInkLoop()
      if (tab === 'lyric') {
        scrollLyricToActive(true)
        spawnLyricInkDrop()
      } else if (tab === 'mv' && !wasOpen) {
        pendingMvSeekTime = state.currentTime
        pendingMvAutoPlay = true
        pauseAudioForMv()
      }
    } else {
      clearIdleTimer()
      controlsVisible.value = true
      stopInkLoop()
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
      spawnLyricInkDrop()
    }
  }
)

watch([drawerOpen, mvBindOpen], ([dOpen, mOpen]) => {
  if (dOpen || mOpen) {
    controlsVisible.value = true
    clearIdleTimer()
  } else if (state.pureOpen) {
    scheduleControlsHide()
  }
})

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
  onUserActivity()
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
  clearIdleTimer()
  stopInkLoop()
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<style scoped>
.pure-ink-theme {
  background-color: var(--bg-paper);
}

.pure-mv-theme {
  background-color: #0b0c0e;
}

.pure-paper-grain {
  background-image:
    radial-gradient(var(--paper-dot-a) 1px, transparent 0),
    radial-gradient(var(--paper-dot-b) 1px, transparent 0);
  background-size: 26px 26px;
  background-position: 0 0, 13px 13px;
}

.pure-lyric-mask {
  -webkit-mask-image: linear-gradient(180deg, transparent 0%, #000 18%, #000 82%, transparent 100%);
  mask-image: linear-gradient(180deg, transparent 0%, #000 18%, #000 82%, transparent 100%);
  scrollbar-width: none;
}
.pure-lyric-mask::-webkit-scrollbar {
  display: none;
}

@keyframes sun-breath {
  0%, 100% { transform: scale(1); opacity: 0.85; }
  50% { transform: scale(1.08); opacity: 1; }
}
.pure-sun-breath {
  transform-origin: 475px 105px;
  animation: sun-breath 10s ease-in-out infinite;
}

@keyframes mtn-sway {
  0%, 100% { transform: translateX(0px); }
  50% { transform: translateX(-16px); }
}
.pure-mtn-drift {
  animation: mtn-sway 22s ease-in-out infinite;
}
.pure-mtn-drift-slow {
  animation: mtn-sway 32s ease-in-out infinite reverse;
}

@keyframes seal-pulse {
  0%, 100% { transform: scale(1); opacity: 0.85; }
  50% { transform: scale(1.35); opacity: 1; }
}
.pure-seal-pulse {
  animation: seal-pulse 2.4s ease-in-out infinite;
}

@keyframes ink-ripple-out {
  0% { transform: scale(0.86); opacity: 0.42; }
  100% { transform: scale(1.18); opacity: 0; }
}
.pure-ripple-ring {
  animation: ink-ripple-out 4.4s ease-out infinite;
}
.pure-ripple-ring-delay {
  animation: ink-ripple-out 4.4s ease-out 2.2s infinite;
}

@keyframes eq-dance {
  0%, 100% { transform: scaleY(0.45); opacity: 0.65; }
  50% { transform: scaleY(1.15); opacity: 1; }
}
.pure-eq-bar {
  transform-origin: bottom;
  animation: eq-dance 1.3s ease-in-out infinite;
}
.pure-eq-paused {
  animation-play-state: paused;
  opacity: 0.35;
}

.pure-fade-enter-active,
.pure-fade-leave-active {
  transition: opacity 0.32s ease;
}
.pure-fade-enter-from,
.pure-fade-leave-to {
  opacity: 0;
}

.drawer-slide-enter-active,
.drawer-slide-leave-active {
  transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1);
}
.drawer-slide-enter-from,
.drawer-slide-leave-to {
  transform: translateX(100%);
}
</style>
