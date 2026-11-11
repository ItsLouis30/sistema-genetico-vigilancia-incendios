import type {
  DatasetInfo, FourRunsResponse, GAConfig, GraphPreviewResponse,
  HistoricalRecordsResponse, OptimizeResponse, PreviewResponse, ScenarioInput,
} from '../types/api'

const parseError = (body: unknown, status: number): string => {
  if (typeof body === 'object' && body !== null && 'detail' in body) {
    const detail = (body as { detail: unknown }).detail
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) return detail.map((entry) =>
      typeof entry === 'object' && entry !== null && 'msg' in entry
        ? String((entry as { msg: unknown }).msg)
        : 'Entrada inválida').join(' · ')
  }
  return `El servidor respondió con el código ${status}.`
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, { ...options, headers: { 'Content-Type': 'application/json', ...options.headers } })
  } catch {
    throw new Error('No se pudo conectar con FastAPI. Inicia el backend en el puerto 8000.')
  }
  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) throw new Error(parseError(body, response.status))
  return body as T
}

const post = <T>(path: string, payload: unknown): Promise<T> =>
  request<T>(path, { method: 'POST', body: JSON.stringify(payload) })

export const api = {
  health: () => request<{ status: string }>('/health'),
  datasets: () => request<{ datasets: DatasetInfo[] }>('/api/v1/datasets'),
  records: () => request<HistoricalRecordsResponse>('/api/v1/datasets/records'),
  preview: (scenario: ScenarioInput) => post<PreviewResponse>('/api/v1/scenarios/preview', scenario),
  graph: (scenario: ScenarioInput) => post<GraphPreviewResponse>('/api/v1/scenarios/graph', scenario),
  optimize: (scenario: ScenarioInput, ga: GAConfig) =>
    post<OptimizeResponse>('/api/v1/optimize', { scenario, ga, random_samples: 50 }),
  fourRuns: (scenario: ScenarioInput) =>
    post<FourRunsResponse>('/api/v1/experiments/four-runs', { scenario }),
}
