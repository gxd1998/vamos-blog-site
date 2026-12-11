export interface LyricLine {
  time: number
  text: string
}

const TIME_TAG_RE = /\[(\d{1,2}):(\d{2})(?:\.(\d{1,3}))?\]/g

export function parseLrc(raw: string): LyricLine[] {
  if (!raw) return []
  const lines: LyricLine[] = []
  for (const rawLine of raw.replace(/\r\n/g, '\n').split('\n')) {
    const matches = [...rawLine.matchAll(TIME_TAG_RE)]
    if (matches.length === 0) continue
    const text = rawLine.replace(TIME_TAG_RE, '').trim()
    if (!text) continue
    for (const m of matches) {
      const min = Number(m[1])
      const sec = Number(m[2])
      const fracStr = m[3] || '0'
      const frac = fracStr.length === 3 ? Number(fracStr) / 1000 : Number(fracStr) / Math.pow(10, fracStr.length)
      lines.push({ time: min * 60 + sec + frac, text })
    }
  }
  lines.sort((a, b) => a.time - b.time)
  return lines
}

export function findActiveLyricIndex(lines: LyricLine[], currentTime: number): number {
  if (lines.length === 0) return -1
  let idx = -1
  for (let i = 0; i < lines.length; i++) {
    if (currentTime + 0.15 >= lines[i].time) {
      idx = i
    } else {
      break
    }
  }
  return idx
}

export function formatDuration(sec: number): string {
  if (!Number.isFinite(sec) || sec < 0) return '00:00'
  const s = Math.floor(sec)
  const m = Math.floor(s / 60)
  const r = s % 60
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`
}
