const MOCK_RAINS = [40, 68, 75, 120]

function nearestRain(rain: number) {
  return MOCK_RAINS.reduce((best, value) =>
    Math.abs(value - rain) < Math.abs(best - rain) ? value : best
  )
}

function mockUrl(name: string) {
  return `${import.meta.env.BASE_URL}mock/${name}`
}

async function readJson<T>(url: string): Promise<T> {
  const res = await fetch(url)
  if (!res.ok) throw new Error(`${url} ${res.status}`)
  return res.json() as Promise<T>
}

async function liveOrMock<T>(liveUrl: string, mockName: string): Promise<T> {
  if (!import.meta.env.PROD) {
    try {
      return await readJson<T>(liveUrl)
    } catch {
      // Fall through to the cached snapshot used by the static demo.
    }
  }
  return readJson<T>(mockUrl(mockName))
}

export function fetchHealth() {
  if (import.meta.env.PROD) {
    return Promise.resolve({ status: 'static-demo', version: 'cached-snapshots' })
  }
  return liveOrMock<{ status: string; version: string }>('http://localhost:8000/health', 'simulate-68.json').then(
    () => ({ status: 'ok', version: 'live-or-cached' }),
    () => ({ status: 'static-demo', version: 'cached-snapshots' })
  )
}

export function fetchRoads() {
  return liveOrMock<{ features: unknown[] }>('http://localhost:8000/roads', 'roads.json')
}

export function fetchDrainage() {
  return liveOrMock<{ nodes: unknown[]; edges: unknown[] }>('http://localhost:8000/drainage', 'drainage.json')
}

export function fetchSimulation(rainfall: number, horizon: number) {
  const rain = nearestRain(rainfall)
  if (!import.meta.env.PROD) {
    return fetch('http://localhost:8000/simulate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rainfall_mm_hr: rainfall, forecast_horizon_hr: horizon }),
    }).then(async (res) => {
      if (!res.ok) throw new Error('simulate failed')
      return res.json()
    }).catch(() => readJson(mockUrl(`simulate-${rain}.json`)))
  }
  return readJson(mockUrl(`simulate-${rain}.json`))
}

export function fetchRoute(source: string, dest: string, rainfall: number) {
  const rain = nearestRain(rainfall)
  if (!import.meta.env.PROD) {
    return fetch('http://localhost:8000/route', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ source_road_id: source, destination_road_id: dest, rainfall_mm_hr: rainfall }),
    }).then(async (res) => {
      if (!res.ok) throw new Error('route failed')
      return res.json()
    }).catch(() => mockRoute(source, dest, rain))
  }
  return mockRoute(source, dest, rain)
}

async function mockRoute(source: string, dest: string, rain: number) {
  if (source === 'R-04' && dest === 'R-12') {
    return readJson(mockUrl(`route-${rain}.json`))
  }
  return {
    fastest_route: { road_ids: [source, dest], distance_km: 1.2, eta_min: 4, risk_level: 'MEDIUM' },
    safest_route: { road_ids: [source, dest], distance_km: 1.4, eta_min: 5, risk_level: 'LOW' },
    explanation: 'Static GitHub Pages demo. Cached routing is available for the default Kurla sample; other pairs use a simplified placeholder path.',
  }
}
