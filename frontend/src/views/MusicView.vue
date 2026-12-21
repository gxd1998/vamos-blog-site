<template>
  <main class="max-w-5xl mx-auto px-4 sm:px-6 pt-8 pb-14 space-y-7 ink-enter">
    <!-- 顶部栏 -->
    <header class="pb-4 border-b-2 flex flex-wrap items-end justify-between gap-4" style="border-color: var(--ink-primary);">
      <div>
        <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1">
          INK GRAMOPHONE
        </div>
        <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
          听 雨 · 留 声 机
        </h1>
      </div>

      <div class="flex items-center gap-2 text-xs">
        <button
          v-if="isAdmin"
          type="button"
          @click="uploadOpen = !uploadOpen"
          class="px-3.5 py-1.5 rounded-sm font-serif-cn ink-seal cursor-pointer"
        >
          {{ uploadOpen ? '收起传歌' : '+ 上传曲目' }}
        </button>
        <button
          type="button"
          @click="openPureMode('lyric')"
          class="px-3.5 py-1.5 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--seal-red)] flex items-center gap-1.5"
          style="border-color: var(--line-strong); color: var(--ink-primary);"
        >
          <Maximize2 class="w-3.5 h-3.5" />
          全屏纯享
        </button>
        <button
          v-if="state.currentTrack?.mv_url"
          type="button"
          @click="openPureMode('mv')"
          class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer flex items-center gap-1"
          style="border-color: var(--seal-red); color: var(--seal-red); background: var(--seal-red-soft);"
        >
          <Film class="w-3.5 h-3.5" />
          看 MV
        </button>
      </div>
    </header>

    <!-- 管理员：拖拽批量上传音频与 LRC 歌词 -->
    <section
      v-if="isAdmin && uploadOpen"
      class="paper-card rounded-sm p-5 space-y-4 border-l-2"
      style="border-left-color: var(--seal-red);"
    >
      <div class="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 class="font-serif-cn text-sm font-bold text-[var(--ink-primary)]">
            批量传歌入库（支持 MP3 / FLAC / M4A / WAV + 同名 .lrc 歌词 / .mp4 MV）
          </h2>
          <p class="text-xs text-[var(--ink-muted)] mt-0.5">
            自动读取歌名、歌手、专辑、时长与内嵌封面；也可单独拖入同名 .lrc 或 .mp4 自动关联到已有曲目。
          </p>
        </div>
        <select
          v-model="uploadPlaylistId"
          class="px-2.5 py-1 text-xs rounded-sm border bg-transparent text-[var(--ink-primary)]"
          style="border-color: var(--line-strong);"
        >
          <option v-for="pl in state.playlists" :key="pl.id" :value="pl.id">存入：{{ pl.name }}</option>
        </select>
      </div>

      <div
        @dragover.prevent="dragging = true"
        @dragleave.prevent="dragging = false"
        @drop.prevent="onDropMusic"
        @click="fileInputRef?.click()"
        class="border-2 border-dashed rounded-sm p-7 text-center cursor-pointer transition space-y-1.5"
        :style="
          dragging
            ? 'border-color: var(--seal-red); background: var(--seal-red-soft);'
            : 'border-color: var(--line-strong);'
        "
      >
        <Upload class="w-5 h-5 mx-auto text-[var(--seal-red)]" />
        <div class="font-serif-cn text-sm text-[var(--ink-primary)]">
          {{ uploading ? '正在上传并提取音频标签…' : '拖放音频文件与同名 .lrc 歌词到此处，或点击选择' }}
        </div>
        <div class="text-xs font-mono-num text-[var(--ink-muted)]">
          可一次选中多首歌及对应 .lrc 文件同步入库
        </div>
        <input
          ref="fileInputRef"
          type="file"
          accept=".mp3,.flac,.m4a,.wav,.ogg,.aac,.opus,.lrc,.mp4,.webm,.mov,.m4v,.jpg,.jpeg,.png,.webp"
          multiple
          class="hidden"
          @change="onPickMusic"
        />
      </div>

      <div v-if="uploadResults.length > 0" class="space-y-1 text-xs">
        <div
          v-for="(r, idx) in uploadResults"
          :key="idx"
          class="px-3 py-1.5 rounded-sm border flex items-center justify-between"
          style="border-color: var(--line-hair);"
        >
          <span>{{ r.title }} <span v-if="r.artist" class="text-[var(--ink-muted)]">· {{ r.artist }}</span></span>
          <span :style="{ color: r.ok ? 'var(--celadon)' : 'var(--seal-red)' }">
            {{
              r.ok
                ? r.action === 'mv_attached'
                  ? 'MV 已关联'
                  : r.action === 'lrc_attached'
                    ? '歌词已补全'
                    : r.has_mv
                      ? '已入库（含MV）'
                      : r.has_lrc
                        ? '已入库（含歌词）'
                        : '已入库'
                : r.error
            }}
          </span>
        </div>
      </div>
    </section>

    <!-- 主舞台：水墨留声黑胶 + LRC 歌词卷轴 -->
    <section class="paper-card rounded-sm p-6 sm:p-8 space-y-6">
      <div class="grid grid-cols-1 md:grid-cols-12 gap-8 items-center">
        <!-- 左 5 列：留声黑胶唱片 -->
        <div class="md:col-span-5 flex flex-col items-center justify-center relative py-2">
          <!-- 呼吸水墨光晕 -->
          <div
            class="absolute w-64 h-64 rounded-full blur-2xl ink-halo pointer-events-none"
            style="background: radial-gradient(circle, var(--celadon), transparent 70%);"
          />

          <!-- 唱针 -->
          <svg
            class="w-24 h-28 absolute -top-2 right-6 sm:right-10 z-20 pointer-events-none tonearm"
            :class="state.isPlaying ? 'tonearm-on' : 'tonearm-off'"
            viewBox="0 0 110 130"
            fill="none"
          >
            <circle cx="88" cy="20" r="11" fill="var(--bg-paper-deep)" stroke="var(--line-strong)" stroke-width="1.5" />
            <circle cx="88" cy="20" r="4" fill="var(--seal-red)" />
            <path
              d="M88 20 L66 78 L42 104"
              stroke="var(--ink-secondary)"
              stroke-width="3"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
            <rect x="31" y="99" width="14" height="8" rx="2" transform="rotate(-42 31 99)" fill="var(--seal-red)" />
          </svg>

          <!-- 黑胶盘体 -->
          <div
            @click="togglePlay"
            title="点击播放 / 暂停"
            class="relative z-10 w-56 h-56 sm:w-64 sm:h-64 rounded-full p-2.5 shadow-2xl cursor-pointer flex items-center justify-center"
            style="background: var(--code-bg); border: 1px solid var(--line-hair);"
          >
            <div
              class="w-full h-full rounded-full relative flex items-center justify-center vinyl-rotating"
              :class="{ 'vinyl-paused': !state.isPlaying }"
              style="background: repeating-radial-gradient(circle at center, #181715 0px, #181715 2px, #24211e 3px, #181715 5px); box-shadow: inset 0 0 24px rgba(0,0,0,0.85);"
            >
              <div
                class="absolute inset-0 rounded-full"
                style="background: conic-gradient(from 30deg, transparent 0deg, rgba(255,255,255,0.08) 40deg, transparent 90deg, transparent 210deg, rgba(255,255,255,0.06) 250deg, transparent 300deg);"
              />
              <!-- 中央封面 -->
              <div
                class="w-28 h-28 sm:w-32 sm:h-32 rounded-full overflow-hidden relative shadow-lg flex items-center justify-center"
                style="border: 3px solid #141311; background: linear-gradient(135deg, #2d4f58, #3a6860);"
              >
                <img
                  v-if="state.currentTrack?.cover_url"
                  :src="state.currentTrack.cover_url"
                  :alt="state.currentTrack.title"
                  class="w-full h-full object-cover"
                />
                <span v-else class="font-serif-cn text-xl font-bold tracking-widest text-[#ece5d8] select-none">
                  {{ (state.currentTrack?.title || '听雨').slice(0, 2) }}
                </span>
                <div
                  class="absolute inset-0 m-auto w-5 h-5 rounded-full"
                  style="background: var(--bg-paper); border: 2px solid var(--seal-red);"
                />
              </div>
            </div>
          </div>

          <!-- 当前曲名 -->
          <div class="mt-5 text-center space-y-1 max-w-full px-2">
            <div class="flex items-center justify-center gap-2">
              <span class="inline-flex items-end gap-[2px] h-3 shrink-0">
                <span class="w-[2px] h-3 rounded-full eq-1" :class="{ 'eq-paused': !state.isPlaying }" style="background: var(--seal-red);" />
                <span class="w-[2px] h-3 rounded-full eq-2" :class="{ 'eq-paused': !state.isPlaying }" style="background: var(--seal-red);" />
                <span class="w-[2px] h-3 rounded-full eq-3" :class="{ 'eq-paused': !state.isPlaying }" style="background: var(--seal-red);" />
              </span>
              <h2 class="font-serif-cn text-xl font-bold tracking-wider text-[var(--ink-primary)] truncate">
                {{ state.currentTrack?.title || '暂未选曲' }}
              </h2>
            </div>
            <div class="text-xs font-serif-cn text-[var(--ink-muted)] truncate">
              {{ state.currentTrack ? `${state.currentTrack.artist}${state.currentTrack.album ? ` · 《${state.currentTrack.album}》` : ''}` : '从下方曲目单点选一曲，或上传你的私藏音乐' }}
            </div>
          </div>
        </div>

        <!-- 右 7 列：LRC 同步歌词卷轴 -->
        <div class="md:col-span-7 flex flex-col space-y-3">
          <div
            class="flex items-center justify-between pb-2.5 border-b text-xs"
            style="border-color: var(--line-hair);"
          >
            <span class="px-2 py-0.5 rounded-[2px] font-serif-cn" style="background: var(--celadon-soft); color: var(--celadon);">
              {{ activePlaylistName }}
            </span>
            <span class="font-mono-num text-[var(--ink-muted)]">
              {{ state.lyrics.length > 0 ? '点击任意歌词跳转进度' : '纯享意境模式' }}
            </span>
          </div>

          <div
            ref="lyricBoxRef"
            class="lyric-mask h-64 overflow-y-auto pr-2 space-y-1 py-8 scroll-smooth"
          >
            <template v-if="state.lyrics.length > 0">
              <div
                v-for="(line, i) in state.lyrics"
                :key="`${line.time}-${i}`"
                :data-lyric-idx="i"
                @click="seekTo(line.time)"
                class="py-2 px-3 rounded-sm cursor-pointer transition-all duration-300 font-serif-cn"
                :class="i === activeLyricIndex ? 'text-lg sm:text-xl font-bold' : 'text-sm hover:opacity-85'"
                :style="
                  i === activeLyricIndex
                    ? 'color: var(--ink-primary); background: var(--seal-red-soft); border-left: 2.5px solid var(--seal-red);'
                    : 'color: var(--ink-muted); border-left: 2.5px solid transparent;'
                "
              >
                {{ line.text }}
              </div>
            </template>
            <div v-else class="h-full flex flex-col items-center justify-center text-center space-y-2 text-[var(--ink-muted)] font-serif-cn">
              <p class="text-base">「此时无声胜有声，静听曲中意。」</p>
              <p class="text-xs opacity-75">当前曲目未附带 .lrc 歌词文件</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 一体化墨线播控条 -->
      <div class="pt-5 border-t space-y-3.5" style="border-color: var(--line-hair);">
        <div class="flex items-center gap-3 text-xs font-mono-num text-[var(--ink-muted)]">
          <span class="w-11">{{ formatDuration(state.currentTime) }}</span>
          <div class="relative flex-1 flex items-center h-4">
            <div class="w-full h-[3px] rounded-full overflow-hidden" style="background: var(--line-hair);">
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
              :value="state.currentTime"
              @input="onSeekInput"
              class="absolute inset-0 w-full opacity-0 cursor-pointer"
            />
          </div>
          <span class="w-11 text-right">{{ formatDuration(state.duration) }}</span>
        </div>

        <div class="flex flex-wrap items-center justify-between gap-3">
          <button
            type="button"
            @click="cyclePlayMode"
            class="px-2.5 py-1 rounded-sm border text-xs font-serif-cn cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-hair); color: var(--ink-muted);"
          >
            {{ modeText }}
          </button>

          <div class="flex items-center gap-4">
            <button
              type="button"
              @click="prevTrack"
              class="w-9 h-9 rounded-full border flex items-center justify-center cursor-pointer transition hover:border-[var(--seal-red)] text-[var(--ink-primary)]"
              style="border-color: var(--line-hair);"
              aria-label="上一曲"
            >
              <SkipBack class="w-4 h-4" />
            </button>
            <button
              type="button"
              @click="togglePlay"
              class="w-12 h-12 rounded-full flex items-center justify-center text-[#f7f4ee] shadow-lg cursor-pointer transition hover:scale-105"
              style="background: var(--seal-red);"
              :aria-label="state.isPlaying ? '暂停' : '播放'"
            >
              <Pause v-if="state.isPlaying" class="w-5 h-5" />
              <Play v-else class="w-5 h-5 ml-0.5" />
            </button>
            <button
              type="button"
              @click="nextTrack"
              class="w-9 h-9 rounded-full border flex items-center justify-center cursor-pointer transition hover:border-[var(--seal-red)] text-[var(--ink-primary)]"
              style="border-color: var(--line-hair);"
              aria-label="下一曲"
            >
              <SkipForward class="w-4 h-4" />
            </button>
          </div>

          <div class="flex items-center gap-2 text-xs text-[var(--ink-muted)]">
            <Volume2 class="w-4 h-4" />
            <input
              type="range"
              min="0"
              max="1"
              step="0.02"
              :value="state.volume"
              @input="onVolumeInput"
              class="w-20 accent-[var(--seal-red)] cursor-pointer"
            />
          </div>
        </div>
      </div>
    </section>

    <!-- 歌单与曲目清单 -->
    <section v-if="!pureMode" class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <!-- 左侧：私藏歌单（4列） -->
      <div class="lg:col-span-4 paper-card rounded-sm p-5 space-y-3 h-fit">
        <div
          class="flex items-center justify-between pb-2.5 border-b text-xs font-serif-cn tracking-widest"
          style="border-color: var(--line-hair);"
        >
          <span class="font-bold text-[var(--ink-primary)]">私 藏 歌 单</span>
          <span class="font-mono-num text-[var(--ink-muted)]">{{ state.playlists.length }} 辑</span>
        </div>

        <div class="space-y-2">
          <div
            v-for="pl in state.playlists"
            :key="pl.id"
            @click="selectPlaylist(pl.id, false)"
            class="p-3 rounded-sm border cursor-pointer transition flex items-center justify-between gap-2"
            :style="
              state.activePlaylistId === pl.id
                ? 'border-color: var(--seal-red); background: var(--seal-red-soft);'
                : 'border-color: var(--line-hair);'
            "
          >
            <div class="min-w-0">
              <div
                class="font-serif-cn text-sm font-semibold truncate"
                :style="{ color: state.activePlaylistId === pl.id ? 'var(--seal-red)' : 'var(--ink-primary)' }"
              >
                {{ pl.name }}
              </div>
              <div v-if="pl.description" class="text-xs text-[var(--ink-muted)] truncate mt-0.5">
                {{ pl.description }}
              </div>
            </div>
            <div class="flex items-center gap-2 shrink-0">
              <span class="font-mono-num text-xs text-[var(--ink-muted)]">{{ pl.track_count ?? 0 }} 曲</span>
              <button
                v-if="isAdmin && state.playlists.length > 1"
                type="button"
                @click.stop="removePlaylist(pl)"
                class="text-xs text-[var(--seal-red)] opacity-70 hover:opacity-100 cursor-pointer"
                title="删除歌单"
              >
                ×
              </button>
            </div>
          </div>
        </div>

        <!-- 管理员快速新建歌单 -->
        <form v-if="isAdmin" @submit.prevent="createPlaylist" class="pt-2 flex gap-2">
          <input
            v-model="newPlaylistName"
            type="text"
            placeholder="新建歌单名…"
            class="flex-1 px-2.5 py-1.5 text-xs rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
            style="border-color: var(--line-hair);"
          />
          <button type="submit" class="px-3 py-1.5 rounded-sm text-xs ink-seal cursor-pointer shrink-0">
            新建
          </button>
        </form>
      </div>

      <!-- 右侧：曲目清单（8列） -->
      <div class="lg:col-span-8 paper-card rounded-sm p-5 space-y-3">
        <div
          class="flex items-center justify-between pb-2.5 border-b text-xs font-serif-cn tracking-widest"
          style="border-color: var(--line-hair);"
        >
          <span class="font-bold text-[var(--ink-primary)]">曲 目 清 单</span>
          <span class="font-mono-num text-[var(--ink-muted)]">{{ state.tracks.length }} TRACKS</span>
        </div>

        <div v-if="state.tracks.length === 0" class="py-10 text-center text-xs font-serif-cn text-[var(--ink-muted)]">
          该歌单暂无曲目{{ isAdmin ? '，点右上角「+ 上传曲目」即可拖入音频' : '' }}。
        </div>

        <div v-else class="divide-y" style="border-color: var(--line-hair);">
          <div
            v-for="(t, i) in state.tracks"
            :key="t.id"
            @click="playTrack(t)"
            class="py-3 px-2.5 flex items-center justify-between gap-3 cursor-pointer rounded-sm transition hover:bg-[var(--seal-red-soft)]"
            style="border-color: var(--line-hair);"
            :style="state.currentTrack?.id === t.id ? 'background: var(--seal-red-soft);' : ''"
          >
            <div class="flex items-center gap-3.5 min-w-0">
              <span
                class="w-6 font-mono-num text-xs text-center shrink-0"
                :style="{ color: state.currentTrack?.id === t.id ? 'var(--seal-red)' : 'var(--ink-muted)' }"
              >
                {{ state.currentTrack?.id === t.id ? '♪' : String(i + 1).padStart(2, '0') }}
              </span>
              <div class="min-w-0">
                <div
                  class="font-serif-cn text-sm font-semibold truncate"
                  :style="{ color: state.currentTrack?.id === t.id ? 'var(--seal-red)' : 'var(--ink-primary)' }"
                >
                  {{ t.title }}
                </div>
                <div class="text-xs text-[var(--ink-muted)] truncate">
                  {{ t.artist }}{{ t.album ? ` · ${t.album}` : '' }}
                </div>
              </div>
            </div>

            <div class="flex items-center gap-2.5 shrink-0 text-xs">
              <button
                v-if="t.mv_url"
                type="button"
                @click.stop="playTrackMv(t)"
                class="px-1.5 py-0.5 rounded-[2px] font-mono-num text-[11px] cursor-pointer hover:opacity-85"
                style="background: var(--seal-red-soft); color: var(--seal-red);"
                title="进入纯享模式播放 MV"
              >
                MV
              </button>
              <span
                v-if="t.lrc_url"
                class="px-1.5 py-0.5 rounded-[2px] font-mono-num text-[11px]"
                style="background: var(--celadon-soft); color: var(--celadon);"
              >
                LRC
              </span>
              <span class="font-mono-num text-[var(--ink-muted)]">
                {{ t.duration ? formatDuration(t.duration) : '--:--' }}
              </span>
              <button
                v-if="isAdmin"
                type="button"
                @click.stop="openMvModal(t)"
                class="px-1.5 py-0.5 rounded-[2px] border text-[11px] font-serif-cn cursor-pointer hover:border-[var(--seal-red)]"
                style="border-color: var(--line-hair); color: var(--ink-secondary);"
                :title="t.mv_url ? '修改或移除关联 MV' : '上传或关联 MV 视频'"
              >
                {{ t.mv_url ? '改MV' : '+MV' }}
              </button>
              <button
                v-if="isAdmin"
                type="button"
                @click.stop="removeTrack(t)"
                class="text-[var(--seal-red)] opacity-70 hover:opacity-100 cursor-pointer"
                title="删除曲目"
              >
                <Trash2 class="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- 管理员：单曲 MV 关联弹窗 -->
    <Teleport to="body">
      <div
        v-if="mvModalTrack"
        @click.self="mvModalTrack = null"
        class="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
      >
        <div
          class="w-full max-w-md paper-card rounded-sm p-5 space-y-4 shadow-2xl"
          style="background: var(--bg-card-solid); border-color: var(--line-strong);"
        >
          <div class="flex items-center justify-between gap-2">
            <h3 class="font-serif-cn text-base font-bold text-[var(--ink-primary)] truncate">
              关联 MV · {{ mvModalTrack.title }}
            </h3>
            <button
              type="button"
              @click="mvModalTrack = null"
              class="text-sm text-[var(--ink-muted)] hover:text-[var(--ink-primary)] cursor-pointer"
            >
              ✕
            </button>
          </div>

          <div class="space-y-3 text-xs">
            <div>
              <label class="block text-[var(--ink-muted)] mb-1.5">
                方式一：上传本地 MV 视频（mp4 / webm / mov，≤150MB）
              </label>
              <input
                type="file"
                accept=".mp4,.webm,.mov,.m4v"
                :disabled="mvSubmitting"
                @change="onUploadTrackMvFile"
                class="w-full text-xs text-[var(--ink-primary)]"
              />
            </div>

            <div class="pt-3 border-t space-y-2" style="border-color: var(--line-hair);">
              <label class="block text-[var(--ink-muted)]">
                方式二：填写视频直链 URL（例如 NAS/外链 mp4）
              </label>
              <div class="flex gap-2">
                <input
                  v-model="mvUrlDraft"
                  type="text"
                  placeholder="https://... 或 /media/music/mv/xxx.mp4"
                  class="flex-1 px-2.5 py-1.5 rounded-sm border bg-transparent text-[var(--ink-primary)] outline-none focus:border-[var(--seal-red)]"
                  style="border-color: var(--line-strong);"
                />
                <button
                  type="button"
                  :disabled="mvSubmitting"
                  @click="saveTrackMvUrl"
                  class="px-3.5 py-1.5 rounded-sm ink-seal font-serif-cn cursor-pointer disabled:opacity-50"
                >
                  {{ mvSubmitting ? '保存中' : '保存' }}
                </button>
              </div>
            </div>

            <div v-if="mvModalTrack.mv_url" class="pt-2 flex items-center justify-between">
              <span class="text-[var(--ink-muted)] truncate max-w-[260px]">当前：{{ mvModalTrack.mv_url }}</span>
              <button
                type="button"
                :disabled="mvSubmitting"
                @click="clearTrackMv"
                class="text-[var(--seal-red)] hover:underline cursor-pointer shrink-0"
              >
                解绑并删除
              </button>
            </div>

            <div v-if="mvFeedback" class="text-[var(--seal-red)]">{{ mvFeedback }}</div>
          </div>
        </div>
      </div>
    </Teleport>
  </main>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { Film, Maximize2, Pause, Play, SkipBack, SkipForward, Trash2, Upload, Volume2 } from 'lucide-vue-next'
import { api, type MusicPlaylist, type MusicTrack } from '@/api'
import { usePlayer } from '@/stores/player'
import { formatDuration } from '@/utils/lrc'

const {
  state,
  activeLyricIndex,
  refreshPlaylists,
  selectPlaylist,
  playTrack,
  togglePlay,
  seekTo,
  setVolume,
  cyclePlayMode,
  prevTrack,
  nextTrack,
  openPureMode,
  updateTrackMvLocally,
} = usePlayer()

const isAdmin = ref(false)
const pureMode = ref(false)
const mvModalTrack = ref<MusicTrack | null>(null)
const mvUrlDraft = ref('')
const mvSubmitting = ref(false)
const mvFeedback = ref('')
const uploadOpen = ref(false)
const uploadPlaylistId = ref<number | null>(null)
const dragging = ref(false)
const uploading = ref(false)
const uploadResults = ref<any[]>([])
const fileInputRef = ref<HTMLInputElement | null>(null)
const lyricBoxRef = ref<HTMLElement | null>(null)
const newPlaylistName = ref('')

const activePlaylistName = computed(
  () => state.playlists.find((p) => p.id === state.activePlaylistId)?.name || '听雨独酌'
)

const progressPct = computed(() =>
  state.duration > 0 ? Math.min(100, (state.currentTime / state.duration) * 100) : 0
)

const modeText = computed(() => {
  if (state.playMode === 'single') return '↻ 单曲循环'
  if (state.playMode === 'shuffle') return '⤮ 随机漫听'
  return '↻ 顺序循环'
})

watch(activeLyricIndex, async (idx) => {
  if (idx < 0 || !lyricBoxRef.value) return
  await nextTick()
  const el = lyricBoxRef.value.querySelector(`[data-lyric-idx="${idx}"]`) as HTMLElement | null
  if (el) {
    const targetTop = el.offsetTop - lyricBoxRef.value.clientHeight / 2 + el.clientHeight / 2
    lyricBoxRef.value.scrollTo({ top: Math.max(0, targetTop), behavior: 'smooth' })
  }
})

function onSeekInput(e: Event) {
  seekTo(Number((e.target as HTMLInputElement).value))
}

function onVolumeInput(e: Event) {
  setVolume(Number((e.target as HTMLInputElement).value))
}

async function handleMusicUpload(files: FileList | File[]) {
  const arr = Array.from(files)
  if (arr.length === 0) return
  uploading.value = true
  try {
    const fd = new FormData()
    arr.forEach((f) => fd.append('files', f))
    const pid = uploadPlaylistId.value || state.activePlaylistId
    if (pid) fd.append('playlist_id', String(pid))
    const res = await api.adminUploadMusic(fd)
    uploadResults.value = res.results || []
    await refreshPlaylists(pid ?? undefined)
  } finally {
    uploading.value = false
  }
}

function onDropMusic(e: DragEvent) {
  dragging.value = false
  if (e.dataTransfer?.files) handleMusicUpload(e.dataTransfer.files)
}

function onPickMusic(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files) handleMusicUpload(input.files)
  input.value = ''
}

async function createPlaylist() {
  if (!newPlaylistName.value.trim()) return
  const created = await api.adminCreatePlaylist({ name: newPlaylistName.value.trim() })
  newPlaylistName.value = ''
  await refreshPlaylists(created.id)
}

async function removePlaylist(pl: MusicPlaylist) {
  if (!window.confirm(`确认删除歌单「${pl.name}」及其全部曲目？`)) return
  await api.adminDeletePlaylist(pl.id)
  await refreshPlaylists()
}

async function removeTrack(t: MusicTrack) {
  if (!window.confirm(`确认删除《${t.title}》？`)) return
  await api.adminDeleteTrack(t.id)
  await refreshPlaylists(state.activePlaylistId ?? undefined)
}

async function playTrackMv(t: MusicTrack) {
  await playTrack(t)
  openPureMode('mv')
}

function openMvModal(t: MusicTrack) {
  mvModalTrack.value = t
  mvUrlDraft.value = t.mv_url || ''
  mvFeedback.value = ''
}

async function onUploadTrackMvFile(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  const track = mvModalTrack.value
  if (!file || !track) return
  mvSubmitting.value = true
  mvFeedback.value = '正在上传 MV 视频，请稍候…'
  try {
    const res = await api.adminUploadTrackMv(track.id, file)
    updateTrackMvLocally(track.id, res.mv_url)
    mvModalTrack.value = null
  } catch (err: any) {
    mvFeedback.value = err?.message || '上传失败'
  } finally {
    mvSubmitting.value = false
    input.value = ''
  }
}

async function saveTrackMvUrl() {
  const track = mvModalTrack.value
  if (!track) return
  mvSubmitting.value = true
  mvFeedback.value = ''
  try {
    const url = mvUrlDraft.value.trim()
    const res = await api.adminUpdateTrack(track.id, { mv_url: url })
    updateTrackMvLocally(track.id, res.mv_url ?? url)
    mvModalTrack.value = null
  } catch (err: any) {
    mvFeedback.value = err?.message || '保存失败'
  } finally {
    mvSubmitting.value = false
  }
}

async function clearTrackMv() {
  const track = mvModalTrack.value
  if (!track) return
  mvSubmitting.value = true
  mvFeedback.value = ''
  try {
    await api.adminDeleteTrackMv(track.id)
    updateTrackMvLocally(track.id, '')
    mvModalTrack.value = null
  } catch (err: any) {
    mvFeedback.value = err?.message || '删除失败'
  } finally {
    mvSubmitting.value = false
  }
}

onMounted(async () => {
  api.authMe().then((r) => (isAdmin.value = r.authenticated)).catch(() => {})
  await refreshPlaylists()
  uploadPlaylistId.value = state.activePlaylistId
})
</script>
