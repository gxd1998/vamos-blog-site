import { computed, reactive } from 'vue'
import { api, type MusicPlaylist, type MusicTrack } from '@/api'
import { findActiveLyricIndex, parseLrc, type LyricLine } from '@/utils/lrc'
import { syncNativeAudio } from '@/utils/nativeBridge'

export type PlayMode = 'list' | 'single' | 'shuffle'

const audio = new Audio()
audio.preload = 'metadata'

const state = reactive({
  playlists: [] as MusicPlaylist[],
  activePlaylistId: null as number | null,
  tracks: [] as MusicTrack[],
  currentTrack: null as MusicTrack | null,
  isPlaying: false,
  currentTime: 0,
  duration: 0,
  volume: 0.8,
  playMode: 'list' as PlayMode,
  lyrics: [] as LyricLine[],
  loading: false,
  initialized: false,
})

audio.volume = state.volume

audio.addEventListener('timeupdate', () => {
  state.currentTime = audio.currentTime
})

audio.addEventListener('loadedmetadata', () => {
  if (Number.isFinite(audio.duration) && audio.duration > 0) {
    state.duration = audio.duration
  }
})

audio.addEventListener('play', () => {
  state.isPlaying = true
  syncNativeAudio(true, state.currentTrack?.title || '听雨 · 留声机', state.currentTrack?.artist || '')
})

audio.addEventListener('pause', () => {
  state.isPlaying = false
  syncNativeAudio(false, '', '')
})

audio.addEventListener('ended', () => {
  if (state.playMode === 'single') {
    audio.currentTime = 0
    audio.play().catch(() => {})
  } else {
    nextTrack()
  }
})

async function loadLyrics(lrcUrl: string) {
  state.lyrics = []
  if (!lrcUrl) return
  try {
    const res = await fetch(lrcUrl)
    if (!res.ok) return
    const text = await res.text()
    state.lyrics = parseLrc(text)
  } catch {
    state.lyrics = []
  }
}

export async function refreshPlaylists(preferredId?: number) {
  state.loading = true
  try {
    state.playlists = await api.musicPlaylists()
    if (state.playlists.length > 0) {
      const target =
        preferredId && state.playlists.some((p) => p.id === preferredId)
          ? preferredId
          : state.activePlaylistId && state.playlists.some((p) => p.id === state.activePlaylistId)
            ? state.activePlaylistId
            : state.playlists[0].id
      await selectPlaylist(target, false)
    } else {
      state.tracks = []
    }
    state.initialized = true
  } finally {
    state.loading = false
  }
}

export async function selectPlaylist(playlistId: number, autoPlayFirst = false) {
  state.activePlaylistId = playlistId
  const detail = await api.musicPlaylistDetail(playlistId)
  state.tracks = detail.tracks || []
  if (state.tracks.length > 0) {
    if (autoPlayFirst) {
      await playTrack(state.tracks[0])
    } else if (!state.currentTrack) {
      await loadTrack(state.tracks[0], false)
    }
  }
}

export async function loadTrack(track: MusicTrack, autoplay = true) {
  const isSame = state.currentTrack?.id === track.id && audio.src.endsWith(track.audio_url)
  state.currentTrack = track
  if (!isSame) {
    audio.src = track.audio_url
    state.currentTime = 0
    state.duration = track.duration || 0
    loadLyrics(track.lrc_url)
  }
  if ('mediaSession' in navigator) {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: track.title,
      artist: track.artist || '未知歌手',
      album: track.album || '一方隅 · 听雨',
    })
  }
  if (autoplay) {
    try {
      await audio.play()
    } catch {
      state.isPlaying = false
    }
  }
}

export async function playTrack(track: MusicTrack) {
  await loadTrack(track, true)
}

export function togglePlay() {
  if (!state.currentTrack) {
    if (state.tracks.length > 0) playTrack(state.tracks[0])
    return
  }
  if (state.isPlaying) {
    audio.pause()
  } else {
    audio.play().catch(() => {})
  }
}

export function seekTo(seconds: number) {
  if (!state.currentTrack) return
  const target = Math.max(0, Math.min(seconds, state.duration || audio.duration || 0))
  audio.currentTime = target
  state.currentTime = target
}

export function setVolume(vol: number) {
  const clamped = Math.max(0, Math.min(1, vol))
  state.volume = clamped
  audio.volume = clamped
}

export function cyclePlayMode() {
  const order: PlayMode[] = ['list', 'single', 'shuffle']
  state.playMode = order[(order.indexOf(state.playMode) + 1) % order.length]
}

export function prevTrack() {
  if (state.tracks.length === 0) return
  const idx = state.tracks.findIndex((t) => t.id === state.currentTrack?.id)
  const prevIdx = idx <= 0 ? state.tracks.length - 1 : idx - 1
  playTrack(state.tracks[prevIdx])
}

export function nextTrack() {
  if (state.tracks.length === 0) return
  const idx = state.tracks.findIndex((t) => t.id === state.currentTrack?.id)
  if (state.playMode === 'shuffle' && state.tracks.length > 1) {
    let rand = idx
    while (rand === idx) {
      rand = Math.floor(Math.random() * state.tracks.length)
    }
    playTrack(state.tracks[rand])
    return
  }
  const nextIdx = idx < 0 || idx >= state.tracks.length - 1 ? 0 : idx + 1
  playTrack(state.tracks[nextIdx])
}

export const activeLyricIndex = computed(() => findActiveLyricIndex(state.lyrics, state.currentTime))
export const currentLyricText = computed(() => {
  const idx = activeLyricIndex.value
  return idx >= 0 && state.lyrics[idx] ? state.lyrics[idx].text : ''
})

export function usePlayer() {
  return {
    state,
    activeLyricIndex,
    currentLyricText,
    refreshPlaylists,
    selectPlaylist,
    playTrack,
    loadTrack,
    togglePlay,
    seekTo,
    setVolume,
    cyclePlayMode,
    prevTrack,
    nextTrack,
  }
}
