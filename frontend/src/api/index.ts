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

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(url, {
    credentials: 'include',
    ...init,
    headers: {
      ...(init.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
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
}
