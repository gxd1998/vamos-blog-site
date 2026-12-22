import { getReaderId } from '@/utils/readerId'

export interface Category {
  id: number
  name: string
  slug: string
  sort_order: number
  article_count?: number
}

export interface Tag {
  id: number
  name: string
  slug: string
  article_count?: number
}

export interface ArticleItem {
  id: number
  title: string
  summary: string
  cover_url: string
  category_id: number | null
  category_name: string | null
  category_slug: string | null
  is_top: number
  status: number
  is_visible: number
  view_count: number
  like_count: number
  read_minutes?: number
  created_at: string
  updated_at: string
  tags: Tag[]
}

export interface ArticleDetail extends ArticleItem {
  content: string
  liked: boolean
  prev: { id: number; title: string } | null
  next: { id: number; title: string } | null
}

export interface Poem {
  index: number
  title: string
  dynasty: string
  author: string
  lines: string[]
}

export interface DocsGroup {
  category_id: number | null
  category_name: string
  articles: {
    id: number
    title: string
    summary: string
    is_top: number
    is_visible: number
    status: number
    created_at: string
    updated_at: string
  }[]
}

export interface MusicPlaylist {
  id: number
  name: string
  description: string
  cover_url: string
  sort_order: number
  track_count?: number
  tracks?: MusicTrack[]
}

export interface MusicTrack {
  id: number
  playlist_id: number
  title: string
  artist: string
  album: string
  cover_url: string
  audio_url: string
  lrc_url: string
  mv_url: string
  duration: number
  sort_order: number
  created_at?: string
}

export interface NovelBook {
  id?: number
  book_id: string
  title: string
  author: string
  description: string
  cover_url: string
  category: string
  status?: number
  word_count: number
  score?: number | null
  chapters_count: number
  download_status: string
  file_path?: string
  file_format?: string
  progress_chapter?: number | null
  progress_offset?: number | null
  last_read_at?: string | null
  in_shelf?: boolean
  progress?: { chapter_index: number; char_offset: number } | null
  updated_at?: string
}

export interface NovelChapterMeta {
  id: number
  chapter_index: number
  title: string
  word_count: number
}

export interface NovelChapterDetail extends NovelChapterMeta {
  content: string
  book_title: string
  book_key: string
  total_chapters: number
  has_prev: boolean
  has_next: boolean
}

export interface NovelJob {
  id: number
  book_id: number
  book_title?: string
  tomato_id?: string
  status: string
  progress_percent: number
  message: string
  created_at: string
  updated_at: string
}

export interface CustomTheme {
  id: number
  name: string
  slug: string
  description: string
  mode: 'light' | 'dark'
  bg_color: string
  accent_color: string
  sub_color: string
  wallpaper_url: string
  wallpaper_opacity: number
  fx_type: 'none' | 'snow' | 'rain' | 'leaf' | 'glow'
  playlist_id: number | null
  playlist_name?: string | null
  sort_order: number
}

export interface ChronicleItem {
  id: number
  title: string
  category: 'game' | 'anime' | 'movie' | 'book'
  status: 'want' | 'doing' | 'done'
  rating: number
  cover_url: string
  creator: string
  review: string
  finished_at: string
  created_at: string
}

export interface HomelabServiceItem {
  id: number
  name: string
  url: string
  group_name: string
  description: string
  badge: string
  check_url: string
  sort_order: number
}

export interface HomelabStats {
  hostname: string
  os: string
  cpu_cores: number
  load_avg: number[]
  uptime_seconds: number
  memory: { total_mb: number; used_mb: number; available_mb: number; percent: number }
  disk: { total_gb: number; used_gb: number; free_gb: number; percent: number }
}

export interface HomelabPingResult {
  id: number
  online: boolean
  status_code: number
  latency_ms: number
}

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  const extraHeaders: Record<string, string> = {}
  if (url.startsWith('/api/novel')) {
    extraHeaders['X-Reader-Id'] = getReaderId()
  }
  const res = await fetch(url, {
    credentials: 'include',
    ...init,
    headers: {
      ...(init.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...extraHeaders,
      ...(init.headers || {}),
    },
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    throw new Error(data.msg || data.detail || `请求失败 (${res.status})`)
  }
  return data as T
}

export const api = {
  // 认证
  authMe: () => request<{ authenticated: boolean }>('/api/auth/me'),
  login: (password: string) =>
    request<{ authenticated: boolean; token: string }>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ password }),
    }),
  logout: () => request<{ authenticated: boolean }>('/api/auth/logout', { method: 'POST' }),

  // 博客公开
  stats: () =>
    request<{ articles: number; categories: number; tags: number; views: number }>('/api/blog/stats'),
  poem: (exclude?: number) =>
    request<Poem>(`/api/blog/poem${exclude !== undefined ? `?exclude=${exclude}` : ''}`),
  categories: () => request<Category[]>('/api/blog/categories'),
  tags: () => request<Tag[]>('/api/blog/tags'),
  articles: (params: Record<string, string | number | undefined> = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v))
    })
    return request<{ items: ArticleItem[]; total: number; page: number; page_size: number }>(
      `/api/blog/articles?${qs.toString()}`
    )
  },
  articleDetail: (id: number) => request<ArticleDetail>(`/api/blog/articles/${id}`),
  toggleLike: (id: number) =>
    request<{ liked: boolean; like_count: number }>(`/api/blog/articles/${id}/like`, {
      method: 'POST',
    }),
  docsTree: () => request<DocsGroup[]>('/api/blog/docs/tree'),
  archive: () =>
    request<{ year: string; articles: ArticleItem[] }[]>('/api/blog/archive'),

  // 天气（兼容 AjaxResult 包装）
  weatherNow: (location: string) =>
    request<{ code: number; data: any }>(`/api/weather/now?location=${encodeURIComponent(location)}`),
  weatherHourly: (location: string) =>
    request<{ code: number; data: any }>(`/api/weather/hourly?location=${encodeURIComponent(location)}`),
  weatherMinutely: (location: string) =>
    request<{ code: number; data: any }>(`/api/weather/minutely?location=${encodeURIComponent(location)}`),
  weatherWarnings: (location: string) =>
    request<{ code: number; data: any }>(`/api/weather/warnings?location=${encodeURIComponent(location)}`),
  weatherAstronomy: (location: string, date?: string) =>
    request<{ code: number; data: any }>(
      `/api/weather/astronomy?location=${encodeURIComponent(location)}${date ? `&date=${date}` : ''}`
    ),
  weatherIndices: (location: string) =>
    request<{ code: number; data: any }>(`/api/weather/indices?location=${encodeURIComponent(location)}`),
  weatherSearchCity: (keyword: string) =>
    request<{ code: number; data: any[] }>(`/api/weather/city/search?keyword=${encodeURIComponent(keyword)}`),
  weatherLocate: () =>
    request<{
      code: number
      data: { id: string; name: string; adm1?: string; adm2?: string; lon?: string; lat?: string; source?: string }
    }>('/api/weather/locate'),

  // 老黄历
  calendarDaily: (date?: string) =>
    request<{ code: number; data: any }>(`/api/calendar/daily${date ? `?date=${date}` : ''}`),
  calendarHours: (date?: string) =>
    request<{ code: number; data: any[] }>(`/api/calendar/hours${date ? `?date=${date}` : ''}`),

  // 管理端
  adminArticles: () => request<ArticleItem[]>('/api/admin/articles'),
  adminArticle: (id: number) => request<any>(`/api/admin/articles/${id}`),
  adminCreateArticle: (payload: any) =>
    request<{ id: number; title: string }>('/api/admin/articles', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adminUpdateArticle: (id: number, payload: any) =>
    request<{ id: number; title: string }>(`/api/admin/articles/${id}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  adminDeleteArticle: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/articles/${id}`, { method: 'DELETE' }),
  adminImportMarkdown: (formData: FormData) =>
    request<{ results: any[] }>('/api/admin/import/markdown', {
      method: 'POST',
      body: formData,
    }),
  adminUploadImage: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return request<{ url: string }>('/api/admin/upload/image', {
      method: 'POST',
      body: fd,
    })
  },
  adminCreateCategory: (payload: { name: string; slug?: string; sort_order?: number }) =>
    request<Category>('/api/admin/categories', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adminDeleteCategory: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/categories/${id}`, { method: 'DELETE' }),
  adminCreateTag: (payload: { name: string; slug?: string }) =>
    request<Tag>('/api/admin/tags', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adminDeleteTag: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/tags/${id}`, { method: 'DELETE' }),
  adminAccessLogs: (params: { scope?: 'novel' | 'all'; days?: number; hide_bots?: boolean; limit?: number } = {}) => {
    const qs = new URLSearchParams()
    if (params.scope) qs.set('scope', params.scope)
    if (params.days) qs.set('days', String(params.days))
    if (params.hide_bots !== undefined) qs.set('hide_bots', String(params.hide_bots))
    if (params.limit) qs.set('limit', String(params.limit))
    return request<{
      scope: string
      days: number
      hide_bots: boolean
      summary: {
        total_hits: number
        human_hits: number
        bot_hits: number
        unique_ips: number
        daily: { date: string; human: number; bot: number }[]
      }
      readers: {
        reader_id: string
        label: string
        book_count: number
        last_book: string
        last_chapter: number
        last_read_at: string
      }[]
      devices: {
        ip: string
        device: string
        is_bot: boolean
        hits: number
        last_seen: string
        books: string[]
      }[]
      recent: {
        time: string
        ip: string
        device: string
        method: string
        path: string
        action: string
        book_title: string
        status: number
        is_bot: boolean
      }[]
    }>(`/api/admin/access-logs?${qs.toString()}`)
  },
  adminCleanupBotProgress: () =>
    request<{ deleted: number }>('/api/admin/novel/cleanup-bot-progress', { method: 'POST' }),

  // 音乐留声机
  musicPlaylists: () => request<MusicPlaylist[]>('/api/music/playlists'),
  musicPlaylistDetail: (id: number) => request<MusicPlaylist>(`/api/music/playlists/${id}`),
  musicTracks: (playlistId?: number) =>
    request<MusicTrack[]>(
      `/api/music/tracks${playlistId !== undefined ? `?playlist_id=${playlistId}` : ''}`
    ),
  adminCreatePlaylist: (payload: { name: string; description?: string; sort_order?: number }) =>
    request<MusicPlaylist>('/api/admin/music/playlists', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  adminDeletePlaylist: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/music/playlists/${id}`, { method: 'DELETE' }),
  adminUploadMusic: (formData: FormData) =>
    request<{ results: any[] }>('/api/admin/music/upload', {
      method: 'POST',
      body: formData,
    }),
  adminUpdateTrack: (
    id: number,
    payload: { title?: string; artist?: string; album?: string; mv_url?: string; playlist_id?: number; sort_order?: number }
  ) =>
    request<{ updated: boolean; id: number; mv_url?: string }>(`/api/admin/music/tracks/${id}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  adminUploadTrackMv: (id: number, file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return request<{ mv_url: string }>(`/api/admin/music/tracks/${id}/mv`, {
      method: 'POST',
      body: fd,
    })
  },
  adminDeleteTrackMv: (id: number) =>
    request<{ deleted: boolean; id: number }>(`/api/admin/music/tracks/${id}/mv`, { method: 'DELETE' }),
  adminDeleteTrack: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/music/tracks/${id}`, { method: 'DELETE' }),

  // 小说藏书阁
  novelHealth: () => request<{ healthy: boolean }>('/api/novel/health'),
  novelBooks: (keyword?: string) =>
    request<NovelBook[]>(
      `/api/novel/books${keyword ? `?keyword=${encodeURIComponent(keyword)}` : ''}`
    ),
  novelSearch: (keyword: string) =>
    request<NovelBook[]>(`/api/novel/search?keyword=${encodeURIComponent(keyword)}`),
  novelBookDetail: (bookId: string) =>
    request<NovelBook>(`/api/novel/books/${encodeURIComponent(bookId)}`),
  novelDownload: (bookId: string) =>
    request<{ book_id: string; job: NovelJob }>(
      `/api/novel/books/${encodeURIComponent(bookId)}/download`,
      { method: 'POST' }
    ),
  novelUpdateBook: (bookId: string) =>
    request<{ updated: boolean; message: string; job?: NovelJob }>(
      `/api/novel/books/${encodeURIComponent(bookId)}/update`,
      { method: 'POST' }
    ),
  novelUpdateAll: () =>
    request<{ submitted: number; up_to_date: number }>('/api/novel/books/update-all', {
      method: 'POST',
    }),
  novelChapters: (bookId: string) =>
    request<NovelChapterMeta[]>(`/api/novel/books/${encodeURIComponent(bookId)}/chapters`),
  novelChapterContent: (bookId: string, index: number) =>
    request<NovelChapterDetail>(
      `/api/novel/books/${encodeURIComponent(bookId)}/chapters/${index}`
    ),
  novelGetProgress: (bookId: string) =>
    request<{ chapter_index: number; char_offset: number } | null>(
      `/api/novel/books/${encodeURIComponent(bookId)}/progress`
    ),
  novelSaveProgress: (bookId: string, chapter_index: number, char_offset = 0) =>
    request<{ saved: boolean }>(`/api/novel/books/${encodeURIComponent(bookId)}/progress`, {
      method: 'POST',
      body: JSON.stringify({ chapter_index, char_offset }),
    }),
  novelJobs: () => request<NovelJob[]>('/api/novel/jobs'),
  novelClearFailedJobs: () =>
    request<{ deleted: number }>('/api/novel/jobs/failed', { method: 'DELETE' }),
  novelImportLocal: (formData: FormData) =>
    request<{ id: number; book_id: string; title: string; chapters_count: number }>(
      '/api/novel/import',
      { method: 'POST', body: formData }
    ),
  novelReparse: (bookId: string) =>
    request<{ reparsed: boolean; chapters_count: number }>(
      `/api/novel/books/${encodeURIComponent(bookId)}/reparse`,
      { method: 'POST' }
    ),
  novelDeleteBook: (bookId: string) =>
    request<{ deleted: boolean }>(`/api/novel/books/${encodeURIComponent(bookId)}`, {
      method: 'DELETE',
    }),

  // 四时画卷自定义主题
  themes: () => request<CustomTheme[]>('/api/themes'),
  adminCreateTheme: (formData: FormData) =>
    request<CustomTheme>('/api/admin/themes', { method: 'POST', body: formData }),
  adminUpdateTheme: (id: number, formData: FormData) =>
    request<CustomTheme>(`/api/admin/themes/${id}`, { method: 'PUT', body: formData }),
  adminDeleteTheme: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/themes/${id}`, { method: 'DELETE' }),

  // 阅历墙
  chronicleList: (params: Record<string, string | undefined> = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v)
    })
    return request<{
      items: ChronicleItem[]
      stats: { total: number; by_category: Record<string, number>; by_status: Record<string, number> }
    }>(`/api/chronicle?${qs.toString()}`)
  },
  adminCreateChronicle: (formData: FormData) =>
    request<ChronicleItem>('/api/admin/chronicle', { method: 'POST', body: formData }),
  adminUpdateChronicle: (id: number, formData: FormData) =>
    request<ChronicleItem>(`/api/admin/chronicle/${id}`, { method: 'PUT', body: formData }),
  adminDeleteChronicle: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/chronicle/${id}`, { method: 'DELETE' }),

  // 器物架（仅登录可见）
  homelabStats: () => request<HomelabStats>('/api/admin/homelab/stats'),
  homelabServices: () => request<HomelabServiceItem[]>('/api/admin/homelab/services'),
  homelabCreateService: (payload: Omit<HomelabServiceItem, 'id'>) =>
    request<HomelabServiceItem>('/api/admin/homelab/services', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  homelabUpdateService: (id: number, payload: Omit<HomelabServiceItem, 'id'>) =>
    request<HomelabServiceItem>(`/api/admin/homelab/services/${id}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  homelabDeleteService: (id: number) =>
    request<{ deleted: boolean }>(`/api/admin/homelab/services/${id}`, { method: 'DELETE' }),
  homelabPing: () => request<Record<string, HomelabPingResult>>('/api/admin/homelab/ping'),
}
