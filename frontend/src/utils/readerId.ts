const STORAGE_KEY = 'vamos-novel-reader-id'
const LABEL_KEY = 'vamos-novel-reader-label'

function randomHex(len = 12): string {
  const bytes = new Uint8Array(Math.ceil(len / 2))
  if (typeof crypto !== 'undefined' && crypto.getRandomValues) {
    crypto.getRandomValues(bytes)
  } else {
    for (let i = 0; i < bytes.length; i++) bytes[i] = Math.floor(Math.random() * 256)
  }
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('').slice(0, len)
}

/** 返回 ASCII 安全的 reader_id（用于 X-Reader-Id 请求头，支持中英文书签名跨设备同步） */
export function getReaderId(): string {
  if (typeof localStorage === 'undefined') return 'guest_anon'
  let id = localStorage.getItem(STORAGE_KEY) || ''
  if (!id) {
    id = `dev_${randomHex(12)}`
    localStorage.setItem(STORAGE_KEY, id)
  }
  return id
}

/** 返回用户自定义的书签昵称（未自定义时为空字符串） */
export function getReaderLabel(): string {
  if (typeof localStorage === 'undefined') return ''
  return localStorage.getItem(LABEL_KEY) || ''
}

/** 设置自定义书签同步名（中英文皆可）；传入空串则重置为全新独立设备 ID（进度归零） */
export function setReaderSyncName(name: string): { id: string; label: string } {
  const cleaned = name.trim().slice(0, 24)
  if (!cleaned) {
    const fresh = `dev_${randomHex(12)}`
    localStorage.setItem(STORAGE_KEY, fresh)
    localStorage.removeItem(LABEL_KEY)
    return { id: fresh, label: '' }
  }
  // 使用 ASCII 编码确保 fetch 请求头 100% 合法，同时不同设备输入相同名字映射到同一条库记录
  const encoded = `u_${encodeURIComponent(cleaned.toLowerCase())}`.slice(0, 64)
  localStorage.setItem(STORAGE_KEY, encoded)
  localStorage.setItem(LABEL_KEY, cleaned)
  return { id: encoded, label: cleaned }
}
