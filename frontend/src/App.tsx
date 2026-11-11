import { useEffect, useRef, useState } from 'react'
import { api } from './services/api'
import { Layout, Notice, type View } from './components/Layout'
import { Overview } from './pages/Overview'
import { ScenarioEditor } from './features/scenarios/ScenarioEditor'
import { Optimization } from './pages/Optimization'
import { Comparison } from './pages/Comparison'
import { Graph } from './pages/Graph'
import { Experiments } from './pages/Experiments'
import { History, type SavedRun } from './pages/History'
import type { DatasetInfo, FourRunsResponse, GAConfig, GraphPreviewResponse, HistoricalRecord, ManualDraft, Mode, OptimizeResponse, PreviewResponse, ScenarioInput } from './types/api'
import { validateGa } from './utils/validation'

const pages: View[] = ['overview', 'scenario', 'optimization', 'comparison', 'graph', 'experiments', 'history']
const initialView = (): View => { const value = location.hash.slice(1) as View; return pages.includes(value) ? value : 'overview' }
const defaultGa: Record<keyof GAConfig, string> = { population_size: '50', generations: '100', mutation_probability: '0.02', crossover_probability: '0.8', seed: '42', tournament_size: '3', elite_count: '2' }
const initialHistory = (): SavedRun[] => { try { const value = JSON.parse(localStorage.getItem('vigia_runs_v1') ?? '[]'); return Array.isArray(value) ? value : [] } catch { return [] } }

export default function App() {
  const [view, setView] = useState<View>(initialView)
  const [connection, setConnection] = useState<'online' | 'offline' | 'checking'>('checking')
  const [dataset, setDataset] = useState<DatasetInfo | null>(null)
  const [records, setRecords] = useState<HistoricalRecord[]>([])
  const [preview, setPreview] = useState<PreviewResponse | null>(null)
  const [graph, setGraph] = useState<GraphPreviewResponse | null>(null)
  const [graphLoading, setGraphLoading] = useState(false)
  const [input, setInput] = useState<ScenarioInput | null>(null)
  const [mode, setMode] = useState<Mode>('preloaded')
  const [manual, setManual] = useState<ManualDraft>({ targets: [], candidate_sites: [] })
  const [k, setK] = useState('8'), [radius, setRadius] = useState('20')
  const [ga, setGa] = useState(defaultGa)
  const [optimization, setOptimization] = useState<OptimizeResponse | null>(null)
  const [experiment, setExperiment] = useState<FourRunsResponse | null>(null)
  const [history, setHistory] = useState<SavedRun[]>(initialHistory)
  const [busy, setBusy] = useState<'scenario' | 'optimize' | 'experiment' | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [help, setHelp] = useState(false)
  const requestId = useRef(0)

  const navigate = (page: View) => { location.hash = page; setView(page); setError(null) }
  useEffect(() => { const change = () => setView(initialView()); window.addEventListener('hashchange', change); return () => window.removeEventListener('hashchange', change) }, [])
  useEffect(() => {
    if (!help) return
    const closeOnEscape = (event: KeyboardEvent) => { if (event.key === 'Escape') setHelp(false) }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [help])
  useEffect(() => {
    const timer = window.setInterval(() => {
      api.health().then(() => setConnection('online')).catch(() => setConnection('offline'))
    }, 15000)
    return () => window.clearInterval(timer)
  }, [])
  const save = (kind: SavedRun['kind'], data: SavedRun['data']) => {
    const next = [{ id: `${Date.now()}`, at: new Date().toISOString(), kind, data }, ...history].slice(0, 20)
    setHistory(next)
    try { localStorage.setItem('vigia_runs_v1', JSON.stringify(next)) } catch { setError('La ejecución terminó, pero el navegador no pudo guardar el historial local.') }
  }
  const apply = async (source: ScenarioInput) => {
    const current = ++requestId.current
    setBusy('scenario'); setError(null); setOptimization(null); setExperiment(null); setGraph(null); setInput(null)
    try {
      const response = await api.preview(source)
      if (current !== requestId.current) return
      setPreview(response); setInput(source); setConnection('online'); setGraphLoading(true)
      try { const g = await api.graph(source); if (current === requestId.current) setGraph(g) }
      catch (e) { if (current === requestId.current) setError(`Vista de grafo: ${message(e)}`) }
    } catch (e) { if (current === requestId.current) { setPreview(null); setError(message(e)); if (message(e).includes('No se pudo conectar')) setConnection('offline') } }
    finally { if (current === requestId.current) { setBusy(null); setGraphLoading(false) } }
  }
  useEffect(() => {
    let active = true
    Promise.allSettled([api.health(), api.datasets(), api.records()]).then(async results => {
      if (!active) return
      setConnection(results[0].status === 'fulfilled' ? 'online' : 'offline')
      if (results[1].status === 'fulfilled') {
        const info = results[1].value.datasets[0] ?? null; setDataset(info)
        if (info) { setK(String(info.default_parameters.k)); setRadius(String(info.default_parameters.radius_km)); await apply({ mode: 'preloaded', k: info.default_parameters.k, radius_km: info.default_parameters.radius_km }) }
      } else setError('No se pudo cargar el escenario precargado. Comprueba la conexión y los archivos del backend.')
      if (results[2].status === 'fulfilled') setRecords(results[2].value.records)
      else setError(previous => previous ?? 'No se pudieron cargar los registros históricos. Las celdas y sitios del escenario siguen disponibles.')
    })
    return () => { active = false }
  }, [])
  const optimize = async (config: GAConfig) => {
    if (!input) return
    setBusy('optimize'); setError(null)
    try { const response = await api.optimize(input, config); setOptimization(response); setConnection('online'); navigate('optimization'); save('optimización', response) }
    catch (e) { setError(message(e)); if (message(e).includes('No se pudo conectar')) setConnection('offline') }
    finally { setBusy(null) }
  }
  const optimizeFromOverview = () => {
    const checked = validateGa(ga)
    if (checked.value) void optimize(checked.value)
    else { navigate('optimization'); setError(checked.errors.join(' ')) }
  }
  const fourRuns = async () => {
    if (!input) return
    setBusy('experiment'); setError(null)
    try { const response = await api.fourRuns(input); setExperiment(response); setConnection('online'); save('cuatro corridas', response) }
    catch (e) { setError(message(e)); if (message(e).includes('No se pudo conectar')) setConnection('offline') }
    finally { setBusy(null) }
  }
  const clearHistory = () => { setHistory([]); localStorage.removeItem('vigia_runs_v1') }
  const scenarioName = preview?.scenario.mode === 'manual' ? preview.scenario.scenario_id ?? 'Escenario manual' : 'Amazonas · 2024'
  return <Layout active={view} onNavigate={navigate} onHelp={() => setHelp(true)} connection={connection} scenarioName={scenarioName} origin={preview?.scenario.mode === 'manual' ? 'Entrada manual' : 'MINAM · 2024'}>
    {error && <div style={{ marginBottom: 16 }}><Notice tone="error">{error} <button className="button small ghost" onClick={() => setError(null)} style={{ marginLeft: 9 }}>Cerrar</button></Notice></div>}
    {view === 'overview' && <Overview preview={preview} records={records} result={optimization} onNavigate={navigate} onOptimize={optimizeFromOverview} optimizing={busy === 'optimize'} />}
    {view === 'scenario' && <ScenarioEditor dataset={dataset} preview={preview?.scenario.mode === mode ? preview : null} loading={busy === 'scenario'} onApply={apply} mode={mode} setMode={setMode} manual={manual} setManual={setManual} k={k} setK={setK} radius={radius} setRadius={setRadius} />}
    {view === 'optimization' && <Optimization draft={ga} setDraft={setGa} result={optimization} onRun={optimize} running={busy === 'optimize'} ready={!!input} k={preview?.scenario.parameters.k ?? null} radiusKm={preview?.scenario.parameters.radius_km ?? null} onScenario={() => navigate('scenario')} />}
    {view === 'comparison' && <Comparison result={optimization} />}
    {view === 'graph' && <Graph graph={graph} result={optimization} loading={graphLoading} />}
    {view === 'experiments' && <Experiments result={experiment} onRun={fourRuns} running={busy === 'experiment'} ready={!!input} />}
    {view === 'history' && <History entries={history} onClear={clearHistory} />}
    {help && <div className="help-backdrop" role="presentation" onMouseDown={e => { if (e.target === e.currentTarget) setHelp(false) }}><div className="help-dialog" role="dialog" aria-modal="true" aria-labelledby="help-title"><h2 id="help-title">Guía metodológica</h2><p>El sistema selecciona exactamente K sitios candidatos para maximizar el número de celdas objetivo distintas alcanzadas por un radio geodésico experimental.</p><ul><li><strong>Observado:</strong> registros históricos MINAM de 2024.</li><li><strong>Derivado:</strong> celdas objetivo generadas a partir de esos registros.</li><li><strong>Experimental:</strong> sitios candidatos, K y radio.</li><li><strong>Fitness:</strong> conteo de celdas únicas cubiertas. Una celda cubierta por varios sitios se cuenta una vez.</li></ul><p>La cobertura geométrica no demuestra visibilidad real, detección de incendios ni reducción del riesgo.</p><button className="button primary" onClick={() => setHelp(false)} autoFocus>Cerrar ayuda</button></div></div>}
  </Layout>
}
function message(error: unknown) { return error instanceof Error ? error.message : 'Ocurrió un error inesperado.' }
