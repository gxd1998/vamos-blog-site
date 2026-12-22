<template>
  <main class="max-w-5xl mx-auto px-4 sm:px-6 pt-8 pb-12 space-y-8 ink-enter">
    <!-- 未登录：极简单口令验证 -->
    <section v-if="!authed" class="max-w-md mx-auto mt-10 paper-card rounded-sm p-8 space-y-6">
      <div class="text-center space-y-2">
        <div class="inline-flex w-10 h-10 rounded-[4px] items-center justify-center font-serif-cn font-bold text-sm ink-seal">
          印鉴
        </div>
        <h1 class="font-serif-cn text-2xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
          笔 墨 台
        </h1>
        <p class="text-xs text-[var(--ink-muted)] font-serif-cn">
          个人专属工作台 · 请输入口令开启
        </p>
      </div>

      <form @submit.prevent="doLogin" class="space-y-4">
        <input
          v-model="password"
          type="password"
          placeholder="管理员口令"
          autofocus
          class="w-full px-3.5 py-2.5 text-sm rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
          style="border-color: var(--line-strong);"
        />
        <div v-if="loginErr" class="text-xs text-[var(--seal-red)]">{{ loginErr }}</div>
        <button
          type="submit"
          :disabled="loginLoading"
          class="w-full py-2.5 rounded-sm text-sm font-serif-cn tracking-widest ink-seal cursor-pointer disabled:opacity-50"
        >
          {{ loginLoading ? '核验中…' : '启 印 进 入' }}
        </button>
      </form>
    </section>

    <!-- 已登录：本地写作优先工作台 -->
    <template v-else>
      <header class="pb-5 border-b-2 flex flex-wrap items-end justify-between gap-4" style="border-color: var(--ink-primary);">
        <div>
          <div class="text-xs font-mono-num tracking-widest uppercase text-[var(--ink-muted)] mb-1">
            LOCAL-FIRST STUDIO
          </div>
          <h1 class="font-serif-cn text-2xl sm:text-3xl font-bold tracking-[0.2em] text-[var(--ink-primary)]">
            笔 墨 台
          </h1>
        </div>

        <div class="flex items-center gap-2 text-xs">
          <button
            type="button"
            @click="openNewEditor"
            class="px-3.5 py-1.5 rounded-sm ink-seal font-serif-cn cursor-pointer"
          >
            + 随手记一篇
          </button>
          <button
            type="button"
            @click="doLogout"
            class="px-3 py-1.5 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--seal-red)]"
            style="border-color: var(--line-strong); color: var(--ink-muted);"
          >
            退出
          </button>
        </div>
      </header>

      <!-- 核心区：本地 Markdown 拖拽一键同步 -->
      <section class="paper-card rounded-sm p-6 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="font-serif-cn text-base font-bold text-[var(--ink-primary)]">
              本地 Markdown 一键发布 / 更新
            </h2>
            <p class="text-xs text-[var(--ink-muted)] mt-0.5">
              在 Obsidian / VSCode 写好后直接拖进来，支持 YAML Frontmatter（title / category / tags / summary / date）。
            </p>
          </div>
          <div class="flex flex-wrap items-center gap-3 text-xs">
            <select
              v-model="importCategoryId"
              class="px-2.5 py-1 rounded-sm border bg-transparent text-[var(--ink-primary)]"
              style="border-color: var(--line-hair);"
            >
              <option :value="null">默认分类（优先读 Frontmatter）</option>
              <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
            </select>
            <label class="inline-flex items-center gap-1.5 cursor-pointer text-[var(--ink-secondary)]">
              <input v-model="overwriteByTitle" type="checkbox" />
              <span>同名标题自动更新</span>
            </label>
          </div>
        </div>

        <div
          @dragover.prevent="dragging = true"
          @dragleave.prevent="dragging = false"
          @drop.prevent="onDropFiles"
          @click="fileInputRef?.click()"
          class="border-2 border-dashed rounded-sm p-8 text-center cursor-pointer transition space-y-2"
          :style="
            dragging
              ? 'border-color: var(--seal-red); background: var(--seal-red-soft);'
              : 'border-color: var(--line-strong);'
          "
        >
          <Upload class="w-6 h-6 mx-auto text-[var(--seal-red)]" />
          <div class="font-serif-cn text-sm text-[var(--ink-primary)]">
            {{ importing ? '正在解析与入库…' : '将单个或多个 .md 文件拖拽到此处，或点击选择文件' }}
          </div>
          <div class="text-xs text-[var(--ink-muted)] font-mono-num">
            支持批量同步 · 自动生成摘要 · 同名覆盖更新不丢阅读量
          </div>
          <input
            ref="fileInputRef"
            type="file"
            accept=".md"
            multiple
            class="hidden"
            @change="onPickFiles"
          />
        </div>

        <!-- 导入结果回执 -->
        <div v-if="importResults.length > 0" class="space-y-1.5 pt-1 text-xs">
          <div
            v-for="(r, i) in importResults"
            :key="i"
            class="flex items-center justify-between px-3 py-2 rounded-sm border"
            style="border-color: var(--line-hair);"
          >
            <div class="flex items-center gap-2 min-w-0">
              <span
                class="px-1.5 py-0.5 rounded-[2px] text-[11px]"
                :style="
                  r.ok
                    ? 'background: var(--celadon-soft); color: var(--celadon);'
                    : 'background: var(--seal-red-soft); color: var(--seal-red);'
                "
              >
                {{ r.ok ? (r.action === 'updated' ? '已更新' : '已发布') : '失败' }}
              </span>
              <span class="truncate text-[var(--ink-primary)]">{{ r.title || r.filename }}</span>
              <span v-if="r.error" class="text-[var(--seal-red)]">{{ r.error }}</span>
            </div>
            <router-link
              v-if="r.ok && r.id"
              :to="`/article/${r.id}`"
              class="text-[var(--seal-red)] hover:underline shrink-0 ml-2 font-serif-cn"
            >
              前往阅读 →
            </router-link>
          </div>
        </div>
      </section>

      <!-- Tab 切换：文稿管理 / 分类标签 -->
      <section class="space-y-4">
        <div class="flex items-center gap-6 border-b text-sm font-serif-cn" style="border-color: var(--line-hair);">
          <button
            type="button"
            @click="activeTab = 'articles'"
            class="pb-2.5 border-b-2 transition cursor-pointer"
            :class="activeTab === 'articles' ? 'border-[var(--seal-red)] text-[var(--seal-red)] font-semibold' : 'border-transparent text-[var(--ink-muted)]'"
          >
            文稿管理 ({{ articles.length }})
          </button>
          <button
            type="button"
            @click="activeTab = 'taxonomy'"
            class="pb-2.5 border-b-2 transition cursor-pointer"
            :class="activeTab === 'taxonomy' ? 'border-[var(--seal-red)] text-[var(--seal-red)] font-semibold' : 'border-transparent text-[var(--ink-muted)]'"
          >
            分类与标签 ({{ categories.length }} / {{ tags.length }})
          </button>
          <button
            type="button"
            @click="openLogsTab"
            class="pb-2.5 border-b-2 transition cursor-pointer"
            :class="activeTab === 'logs' ? 'border-[var(--seal-red)] text-[var(--seal-red)] font-semibold' : 'border-transparent text-[var(--ink-muted)]'"
          >
            访客记录
          </button>
        </div>

        <!-- 文稿列表 -->
        <div v-if="activeTab === 'articles'" class="paper-card rounded-sm divide-y" style="border-color: var(--line-hair);">
          <div
            v-for="art in articles"
            :key="art.id"
            class="p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
            style="border-color: var(--line-hair);"
          >
            <div class="min-w-0 space-y-1">
              <div class="flex flex-wrap items-center gap-2">
                <span v-if="art.is_top" class="px-1.5 py-0.2 rounded-[2px] text-[11px] ink-seal">置顶</span>
                <span
                  v-if="art.is_visible === 0"
                  class="px-1.5 py-0.2 rounded-sm text-[11px]"
                  style="background: var(--celadon-soft); color: var(--celadon);"
                >
                  仅自己可见
                </span>
                <router-link
                  :to="`/article/${art.id}`"
                  class="font-serif-cn font-semibold text-[var(--ink-primary)] hover:text-[var(--seal-red)] truncate"
                >
                  {{ art.title }}
                </router-link>
              </div>
              <div class="text-xs font-mono-num text-[var(--ink-muted)]">
                ID #{{ art.id }} · {{ art.category_name || '未分类' }} · 更新 {{ art.updated_at.slice(0, 10) }} · {{ art.view_count }} 阅
              </div>
            </div>

            <div class="flex items-center gap-2 text-xs shrink-0">
              <button
                type="button"
                @click="openEdit(art.id)"
                class="px-2.5 py-1 rounded-sm border cursor-pointer hover:border-[var(--seal-red)]"
                style="border-color: var(--line-hair);"
              >
                微调
              </button>
              <button
                type="button"
                @click="removeArticle(art)"
                class="px-2.5 py-1 rounded-sm border cursor-pointer text-[var(--seal-red)] hover:bg-[var(--seal-red-soft)]"
                style="border-color: var(--line-hair);"
              >
                删除
              </button>
            </div>
          </div>
          <div v-if="articles.length === 0" class="p-8 text-center text-xs text-[var(--ink-muted)]">
            暂无文稿，直接拖入 .md 文件即可发布。
          </div>
        </div>

        <!-- 分类与标签管理 -->
        <div v-else-if="activeTab === 'taxonomy'" class="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div class="paper-card rounded-sm p-5 space-y-4">
            <h3 class="font-serif-cn font-bold text-sm text-[var(--ink-primary)]">门类管理</h3>
            <form @submit.prevent="addCategory" class="flex gap-2">
              <input
                v-model="newCatName"
                type="text"
                placeholder="新分类名称"
                class="flex-1 px-3 py-1.5 text-xs rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
                style="border-color: var(--line-hair);"
              />
              <button type="submit" class="px-3 py-1.5 rounded-sm text-xs ink-seal cursor-pointer">新增</button>
            </form>
            <div class="divide-y text-xs" style="border-color: var(--line-hair);">
              <div
                v-for="c in categories"
                :key="c.id"
                class="py-2 flex items-center justify-between"
                style="border-color: var(--line-hair);"
              >
                <span>{{ c.name }} <span class="font-mono-num text-[var(--ink-muted)]">({{ c.article_count || 0 }})</span></span>
                <button type="button" @click="delCategory(c.id)" class="text-[var(--seal-red)] cursor-pointer hover:underline">删除</button>
              </div>
            </div>
          </div>

          <div class="paper-card rounded-sm p-5 space-y-4">
            <h3 class="font-serif-cn font-bold text-sm text-[var(--ink-primary)]">标签管理</h3>
            <form @submit.prevent="addTag" class="flex gap-2">
              <input
                v-model="newTagName"
                type="text"
                placeholder="新标签名称"
                class="flex-1 px-3 py-1.5 text-xs rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
                style="border-color: var(--line-hair);"
              />
              <button type="submit" class="px-3 py-1.5 rounded-sm text-xs ink-seal cursor-pointer">新增</button>
            </form>
            <div class="flex flex-wrap gap-2">
              <span
                v-for="t in tags"
                :key="t.id"
                class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-sm text-xs border"
                style="border-color: var(--line-hair);"
              >
                <span># {{ t.name }}</span>
                <button type="button" @click="delTag(t.id)" class="text-[var(--seal-red)] cursor-pointer">×</button>
              </span>
            </div>
          </div>
        </div>

        <!-- 访客记录面板 -->
        <div v-else class="space-y-5">
          <!-- 筛选栏 -->
          <div class="paper-card rounded-sm p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div class="flex flex-wrap items-center gap-2">
              <button
                type="button"
                @click="setLogScope('novel')"
                class="px-3 py-1 rounded-sm border font-serif-cn cursor-pointer transition"
                :class="logScope === 'novel' ? 'ink-seal border-transparent' : ''"
                :style="logScope !== 'novel' ? 'border-color: var(--line-hair); color: var(--ink-secondary);' : undefined"
              >
                藏书阁 /novel
              </button>
              <button
                type="button"
                @click="setLogScope('all')"
                class="px-3 py-1 rounded-sm border font-serif-cn cursor-pointer transition"
                :class="logScope === 'all' ? 'ink-seal border-transparent' : ''"
                :style="logScope !== 'all' ? 'border-color: var(--line-hair); color: var(--ink-secondary);' : undefined"
              >
                全站访问
              </button>

              <select
                v-model.number="logDays"
                @change="loadAccessLogs"
                class="px-2.5 py-1 rounded-sm border bg-transparent text-[var(--ink-primary)]"
                style="border-color: var(--line-hair);"
              >
                <option :value="3">最近 3 天</option>
                <option :value="7">最近 7 天</option>
                <option :value="14">最近 14 天</option>
                <option :value="30">最近 30 天</option>
              </select>

              <label class="inline-flex items-center gap-1.5 cursor-pointer text-[var(--ink-secondary)] ml-1">
                <input v-model="logHideBots" type="checkbox" @change="loadAccessLogs" />
                <span>过滤爬虫</span>
              </label>
            </div>

            <div class="flex items-center gap-2">
              <button
                type="button"
                @click="cleanupBots"
                :disabled="cleaningBots"
                class="px-2.5 py-1 rounded-sm border font-serif-cn cursor-pointer hover:border-[var(--seal-red)] disabled:opacity-50"
                style="border-color: var(--line-hair); color: var(--ink-secondary);"
                title="清理爬虫遗留的一次性 dev_xxx 阅读进度"
              >
                {{ cleaningBots ? '清理中…' : '清理爬虫进度' }}
              </button>
              <button
                type="button"
                @click="loadAccessLogs"
                :disabled="logsLoading"
                class="px-3 py-1 rounded-sm ink-seal font-serif-cn cursor-pointer disabled:opacity-50"
              >
                {{ logsLoading ? '刷新中…' : '刷新' }}
              </button>
            </div>
          </div>

          <div v-if="logMsg" class="text-xs font-serif-cn" style="color: var(--celadon);">{{ logMsg }}</div>

          <!-- 核心统计 -->
          <div v-if="accessLogs" class="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div class="paper-card rounded-sm p-4">
              <div class="text-xs text-[var(--ink-muted)] font-serif-cn">真实请求</div>
              <div class="text-2xl font-mono-num font-bold text-[var(--ink-primary)] mt-1">
                {{ accessLogs.summary.human_hits }}
              </div>
            </div>
            <div class="paper-card rounded-sm p-4">
              <div class="text-xs text-[var(--ink-muted)] font-serif-cn">独立访客 IP</div>
              <div class="text-2xl font-mono-num font-bold text-[var(--celadon)] mt-1">
                {{ accessLogs.summary.unique_ips }}
              </div>
            </div>
            <div class="paper-card rounded-sm p-4">
              <div class="text-xs text-[var(--ink-muted)] font-serif-cn">已过滤爬虫</div>
              <div class="text-2xl font-mono-num font-bold text-[var(--seal-red)] mt-1">
                {{ accessLogs.summary.bot_hits }}
              </div>
            </div>
            <div class="paper-card rounded-sm p-4">
              <div class="text-xs text-[var(--ink-muted)] font-serif-cn">活跃阅读账号</div>
              <div class="text-2xl font-mono-num font-bold text-[var(--ink-primary)] mt-1">
                {{ accessLogs.readers.length }}
              </div>
            </div>
          </div>

          <!-- 活跃阅读进度（按阅读身份） -->
          <div v-if="accessLogs && accessLogs.readers.length" class="paper-card rounded-sm p-4 space-y-2.5">
            <div class="text-xs font-serif-cn font-bold text-[var(--ink-primary)]">
              藏书阁活跃阅读身份（数据库进度）
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
              <div
                v-for="rd in accessLogs.readers"
                :key="rd.reader_id"
                class="p-2.5 rounded-sm border flex items-center justify-between gap-2"
                style="border-color: var(--line-hair);"
              >
                <div class="min-w-0">
                  <div class="font-serif-cn font-semibold text-[var(--ink-primary)] truncate">
                    {{ rd.label }}
                    <span class="font-mono-num text-[var(--ink-muted)] font-normal">({{ rd.book_count }} 本)</span>
                  </div>
                  <div class="text-[11px] text-[var(--ink-muted)] truncate mt-0.5">
                    最近：《{{ rd.last_book || '未知' }}》第 {{ rd.last_chapter }} 章
                  </div>
                </div>
                <span class="font-mono-num text-[11px] text-[var(--ink-muted)] shrink-0">
                  {{ rd.last_read_at.slice(5, 16) }}
                </span>
              </div>
            </div>
          </div>

          <!-- 访客设备汇总 -->
          <div v-if="accessLogs" class="paper-card rounded-sm overflow-hidden">
            <div class="px-4 py-3 border-b text-xs font-serif-cn font-bold text-[var(--ink-primary)]" style="border-color: var(--line-hair);">
              访客设备汇总（共 {{ accessLogs.devices.length }} 组）
            </div>
            <div v-if="!accessLogs.devices.length" class="p-6 text-center text-xs text-[var(--ink-muted)]">
              该时间段内暂无匹配的访问记录
            </div>
            <div v-else class="divide-y text-xs" style="border-color: var(--line-hair);">
              <div
                v-for="d in accessLogs.devices"
                :key="`${d.ip}-${d.device}`"
                class="px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                style="border-color: var(--line-hair);"
              >
                <div class="min-w-0 space-y-0.5">
                  <div class="flex flex-wrap items-center gap-2">
                    <span class="font-mono-num font-semibold text-[var(--ink-primary)]">{{ d.ip }}</span>
                    <span
                      class="px-1.5 py-0.5 rounded-[2px] text-[11px]"
                      :style="
                        d.is_bot
                          ? 'background: var(--seal-red-soft); color: var(--seal-red);'
                          : 'background: var(--celadon-soft); color: var(--celadon);'
                      "
                    >
                      {{ d.device }}
                    </span>
                  </div>
                  <div v-if="d.books.length" class="text-[11px] text-[var(--ink-muted)] truncate">
                    读过：{{ d.books.join('、') }}
                  </div>
                </div>
                <div class="flex items-center gap-3 font-mono-num text-[11px] text-[var(--ink-muted)] shrink-0">
                  <span>{{ d.hits }} 次</span>
                  <span>{{ d.last_seen.slice(5, 16) }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 最近访问明细 -->
          <div v-if="accessLogs" class="paper-card rounded-sm overflow-hidden">
            <div class="px-4 py-3 border-b text-xs font-serif-cn font-bold text-[var(--ink-primary)]" style="border-color: var(--line-hair);">
              最近访问明细（最新 {{ accessLogs.recent.length }} 条）
            </div>
            <div v-if="!accessLogs.recent.length" class="p-6 text-center text-xs text-[var(--ink-muted)]">
              暂无明细记录
            </div>
            <div v-else class="divide-y text-xs max-h-[460px] overflow-y-auto" style="border-color: var(--line-hair);">
              <div
                v-for="(ev, idx) in accessLogs.recent"
                :key="`${ev.time}-${idx}`"
                class="px-4 py-2.5 flex flex-wrap items-center justify-between gap-2"
                style="border-color: var(--line-hair);"
              >
                <div class="min-w-0 flex flex-wrap items-center gap-2">
                  <span class="font-mono-num text-[11px] text-[var(--ink-muted)]">{{ ev.time.slice(5) }}</span>
                  <span class="font-mono-num text-[var(--ink-secondary)]">{{ ev.ip }}</span>
                  <span class="text-[11px] text-[var(--celadon)]">{{ ev.device }}</span>
                  <span class="font-serif-cn text-[var(--ink-primary)] font-medium">
                    {{ ev.action }}<template v-if="ev.book_title"> · 《{{ ev.book_title }}》</template>
                  </span>
                </div>
                <span
                  class="font-mono-num text-[11px] shrink-0"
                  :style="{ color: ev.status < 400 ? 'var(--ink-muted)' : 'var(--seal-red)' }"
                >
                  {{ ev.status }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>
    </template>

    <!-- 轻量源码快改弹窗 -->
    <Teleport to="body">
      <div
        v-if="editorOpen"
        class="fixed inset-0 z-50 flex items-center justify-center p-4"
        style="background: rgba(12, 11, 9, 0.65); backdrop-filter: blur(4px);"
      >
        <div
          class="w-full max-w-4xl max-h-[90vh] flex flex-col rounded-sm border shadow-2xl overflow-hidden"
          style="background: var(--bg-card-solid); border-color: var(--line-strong);"
        >
          <div class="px-5 py-3.5 border-b flex items-center justify-between" style="border-color: var(--line-hair);">
            <span class="font-serif-cn font-bold text-sm text-[var(--ink-primary)]">
              {{ editForm.id ? `编辑文稿 #${editForm.id}` : '随手记一篇' }}
            </span>
            <div class="flex items-center gap-2 text-xs">
              <label class="px-2.5 py-1 rounded-sm border cursor-pointer hover:border-[var(--seal-red)]" style="border-color: var(--line-hair);">
                插入图片
                <input type="file" accept="image/*" class="hidden" @change="uploadInlineImage" />
              </label>
              <button type="button" @click="saveArticle" class="px-3.5 py-1 rounded-sm ink-seal cursor-pointer">保存</button>
              <button type="button" @click="editorOpen = false" class="px-2.5 py-1 rounded-sm border cursor-pointer" style="border-color: var(--line-hair);">关闭</button>
            </div>
          </div>

          <div class="p-5 overflow-y-auto space-y-3 flex-1">
            <input
              v-model="editForm.title"
              type="text"
              placeholder="文稿标题"
              class="w-full px-3 py-2 text-base font-serif-cn font-bold rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
              style="border-color: var(--line-hair);"
            />
            <div class="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <select
                v-model="editForm.category_id"
                class="px-2.5 py-1.5 rounded-sm border bg-transparent"
                style="border-color: var(--line-hair);"
              >
                <option :value="null">未分类</option>
                <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
              </select>
              <label class="inline-flex items-center gap-2 px-2.5 py-1.5 rounded-sm border" style="border-color: var(--line-hair);">
                <input v-model="editForm.is_top" type="checkbox" :true-value="1" :false-value="0" />
                <span>置顶展示</span>
              </label>
              <label class="inline-flex items-center gap-2 px-2.5 py-1.5 rounded-sm border" style="border-color: var(--line-hair);">
                <input v-model="editForm.is_visible" type="checkbox" :true-value="1" :false-value="0" />
                <span>公开可见</span>
              </label>
            </div>
            <input
              v-model="editForm.summary"
              type="text"
              placeholder="摘要（留空将自动从正文提取）"
              class="w-full px-3 py-1.5 text-xs rounded-sm border bg-transparent outline-none"
              style="border-color: var(--line-hair);"
            />
            <textarea
              v-model="editForm.content"
              rows="16"
              placeholder="Markdown 正文…"
              class="w-full p-3 text-xs font-mono-num leading-relaxed rounded-sm border bg-transparent outline-none focus:border-[var(--seal-red)]"
              style="border-color: var(--line-hair);"
            />
          </div>
        </div>
      </div>
    </Teleport>
  </main>
</template>

<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { Upload } from 'lucide-vue-next'
import { api, type ArticleItem, type Category, type Tag } from '@/api'

const authed = ref(false)
const password = ref('')
const loginErr = ref('')
const loginLoading = ref(false)

const activeTab = ref<'articles' | 'taxonomy' | 'logs'>('articles')
const articles = ref<ArticleItem[]>([])
const categories = ref<Category[]>([])
const tags = ref<Tag[]>([])

const logScope = ref<'novel' | 'all'>('novel')
const logDays = ref(7)
const logHideBots = ref(true)
const logsLoading = ref(false)
const cleaningBots = ref(false)
const logMsg = ref('')
const accessLogs = ref<Awaited<ReturnType<typeof api.adminAccessLogs>> | null>(null)

const fileInputRef = ref<HTMLInputElement | null>(null)
const dragging = ref(false)
const importing = ref(false)
const importCategoryId = ref<number | null>(null)
const overwriteByTitle = ref(true)
const importResults = ref<any[]>([])

const newCatName = ref('')
const newTagName = ref('')

const editorOpen = ref(false)
const editForm = reactive({
  id: null as number | null,
  title: '',
  summary: '',
  content: '',
  cover_url: '',
  category_id: null as number | null,
  tag_ids: [] as number[],
  is_top: 0,
  status: 1,
  is_visible: 1,
})

async function refreshAll() {
  const [a, c, t] = await Promise.all([api.adminArticles(), api.categories(), api.tags()])
  articles.value = a
  categories.value = c
  tags.value = t
}

async function doLogin() {
  loginErr.value = ''
  loginLoading.value = true
  try {
    await api.login(password.value)
    authed.value = true
    password.value = ''
    await refreshAll()
  } catch (err: any) {
    loginErr.value = err.message || '口令验证失败'
  } finally {
    loginLoading.value = false
  }
}

async function doLogout() {
  await api.logout()
  authed.value = false
}

async function uploadMarkdownFiles(fileList: FileList | File[]) {
  const arr = Array.from(fileList).filter((f) => f.name.toLowerCase().endsWith('.md'))
  if (arr.length === 0) return
  importing.value = true
  try {
    const fd = new FormData()
    arr.forEach((f) => fd.append('files', f))
    if (importCategoryId.value !== null) fd.append('category_id', String(importCategoryId.value))
    fd.append('overwrite_by_title', String(overwriteByTitle.value))
    const res = await api.adminImportMarkdown(fd)
    importResults.value = res.results || []
    await refreshAll()
  } finally {
    importing.value = false
  }
}

function onDropFiles(e: DragEvent) {
  dragging.value = false
  if (e.dataTransfer?.files) uploadMarkdownFiles(e.dataTransfer.files)
}

function onPickFiles(e: Event) {
  const input = e.target as HTMLInputElement
  if (input.files) uploadMarkdownFiles(input.files)
  input.value = ''
}

function openNewEditor() {
  Object.assign(editForm, {
    id: null,
    title: '',
    summary: '',
    content: '',
    cover_url: '',
    category_id: null,
    tag_ids: [],
    is_top: 0,
    status: 1,
    is_visible: 1,
  })
  editorOpen.value = true
}

async function openEdit(id: number) {
  const data = await api.adminArticle(id)
  Object.assign(editForm, {
    id: data.id,
    title: data.title,
    summary: data.summary || '',
    content: data.content || '',
    cover_url: data.cover_url || '',
    category_id: data.category_id,
    tag_ids: data.tag_ids || [],
    is_top: data.is_top ?? 0,
    status: data.status ?? 1,
    is_visible: data.is_visible ?? 1,
  })
  editorOpen.value = true
}

async function saveArticle() {
  if (!editForm.title.trim()) return
  const payload = {
    title: editForm.title,
    summary: editForm.summary,
    content: editForm.content,
    cover_url: editForm.cover_url,
    category_id: editForm.category_id,
    tag_ids: editForm.tag_ids,
    is_top: editForm.is_top,
    status: editForm.status,
    is_visible: editForm.is_visible,
  }
  if (editForm.id) {
    await api.adminUpdateArticle(editForm.id, payload)
  } else {
    await api.adminCreateArticle(payload)
  }
  editorOpen.value = false
  await refreshAll()
}

async function uploadInlineImage(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return
  try {
    const res = await api.adminUploadImage(file)
    editForm.content += `\n![${file.name}](${res.url})\n`
  } finally {
    input.value = ''
  }
}

async function removeArticle(art: ArticleItem) {
  if (!window.confirm(`确认删除《${art.title}》？`)) return
  await api.adminDeleteArticle(art.id)
  await refreshAll()
}

async function addCategory() {
  if (!newCatName.value.trim()) return
  await api.adminCreateCategory({ name: newCatName.value.trim() })
  newCatName.value = ''
  await refreshAll()
}

async function delCategory(id: number) {
  if (!window.confirm('删除分类不会删除该分类下文章，确认继续？')) return
  await api.adminDeleteCategory(id)
  await refreshAll()
}

async function addTag() {
  if (!newTagName.value.trim()) return
  await api.adminCreateTag({ name: newTagName.value.trim() })
  newTagName.value = ''
  await refreshAll()
}

async function delTag(id: number) {
  await api.adminDeleteTag(id)
  await refreshAll()
}

function openLogsTab() {
  activeTab.value = 'logs'
  if (!accessLogs.value) loadAccessLogs()
}

function setLogScope(next: 'novel' | 'all') {
  logScope.value = next
  loadAccessLogs()
}

async function loadAccessLogs() {
  logsLoading.value = true
  logMsg.value = ''
  try {
    accessLogs.value = await api.adminAccessLogs({
      scope: logScope.value,
      days: logDays.value,
      hide_bots: logHideBots.value,
      limit: 120,
    })
  } catch (err: any) {
    logMsg.value = err?.message || '加载访客记录失败'
  } finally {
    logsLoading.value = false
  }
}

async function cleanupBots() {
  cleaningBots.value = true
  logMsg.value = ''
  try {
    const res = await api.adminCleanupBotProgress()
    logMsg.value = `已清理 ${res.deleted} 条爬虫垃圾阅读进度`
    await loadAccessLogs()
  } catch (err: any) {
    logMsg.value = err?.message || '清理失败'
  } finally {
    cleaningBots.value = false
  }
}

onMounted(async () => {
  try {
    const me = await api.authMe()
    authed.value = me.authenticated
    if (authed.value) await refreshAll()
  } catch {
    authed.value = false
  }
})
</script>
