import { api } from '@/api'

export interface WeatherCity {
  id: string
  name: string
  adm1?: string
  adm2?: string
  lon?: string
  lat?: string
  source?: string
}

const STORAGE_KEY = 'vamos-weather-city'

export const DEFAULT_FALLBACK_CITY: WeatherCity = {
  id: '101180102',
  name: '巩义',
  adm1: '河南省',
  adm2: '郑州',
  lon: '112.98',
  lat: '34.75',
  source: 'fallback',
}

let inflightLocate: Promise<WeatherCity> | null = null

export function getSavedCity(): WeatherCity | null {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw)
    if (parsed && parsed.id && parsed.name) return parsed
  } catch {
    // 忽略损坏缓存
  }
  return null
}

export function saveSelectedCity(city: WeatherCity) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(city))
}

export async function locateCityByIp(persist = true): Promise<WeatherCity> {
  if (!inflightLocate) {
    inflightLocate = api
      .weatherLocate()
      .then((res) => {
        const d = res.data
        const resolved: WeatherCity =
          d && d.id && d.name
            ? {
                id: d.id,
                name: d.name,
                adm1: d.adm1,
                adm2: d.adm2,
                lon: d.lon,
                lat: d.lat,
                source: d.source,
              }
            : DEFAULT_FALLBACK_CITY
        if (persist) saveSelectedCity(resolved)
        return resolved
      })
      .catch(() => {
        if (persist) saveSelectedCity(DEFAULT_FALLBACK_CITY)
        return DEFAULT_FALLBACK_CITY
      })
      .finally(() => {
        inflightLocate = null
      })
  }
  return inflightLocate
}

/** 首次进入按 IP 自动定位；无法定位兜底河南省郑州市巩义市；已选过城市则记住用户选择。 */
export async function resolveDefaultCity(): Promise<WeatherCity> {
  const saved = getSavedCity()
  if (saved) return saved
  return locateCityByIp(true)
}

export function getMinutelyLocationParam(city: WeatherCity): string {
  if (city.lon && city.lat) return `${city.lon},${city.lat}`
  return city.id
}
