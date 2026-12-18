declare global {
  interface Window {
    VamosNative?: {
      setStatusBar: (hexColor: string, isDarkSurface: boolean) => void
      setReaderMode: (enabled: boolean) => void
      setAudioPlaying: (playing: boolean, title: string, artist: string) => void
      getAppVersion?: () => string
    }
    __vamosNativeKey?: (dir: 'next' | 'prev') => void
  }
}

export function isNativeApp(): boolean {
  return typeof window !== 'undefined' && Boolean(window.VamosNative)
}

export function syncStatusBar(hexColor: string, isDarkSurface: boolean) {
  try {
    window.VamosNative?.setStatusBar(hexColor, isDarkSurface)
  } catch {
    // 浏览器环境忽略
  }
}

export function setNativeReaderMode(enabled: boolean) {
  try {
    window.VamosNative?.setReaderMode(enabled)
  } catch {
    // 浏览器环境忽略
  }
}

export function syncNativeAudio(playing: boolean, title = '', artist = '') {
  try {
    window.VamosNative?.setAudioPlaying(playing, title, artist)
  } catch {
    // 浏览器环境忽略
  }
}
