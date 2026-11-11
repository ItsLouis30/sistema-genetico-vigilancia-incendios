import { ArrowRight, Download, Dna, MapPinned } from 'lucide-react'
import { ConvergencePlot } from '../components/ConvergencePlot'
import { EmptyState, Notice, SectionHeading } from '../components/Layout'
import { GeoMap } from '../features/maps/GeoMap'
import type { HistoricalRecord, OptimizeResponse, PreviewResponse } from '../types/api'
import { downloadJson, downloadResultCsv } from '../utils/download'

export function Overview({ preview, records, result, onNavigate, onOptimize, optimizing }: { preview: PreviewResponse | null; records: HistoricalRecord[]; result: OptimizeResponse | null; onNavigate: (page: 'scenario' | 'optimization') => void; onOptimize: () => void; optimizing: boolean }) {
  const coverage = result?.genetic.coverage
  return <><SectionHeading title="Panel geoespacial" description="Cobertura geométrica exploratoria de celdas históricas de Amazonas. Los radios no representan visibilidad ni detección confirmada." action={<div className="section-actions"><button className="button ghost" onClick={() => onNavigate('scenario')}>Configurar escenario</button><button className="button primary" onClick={onOptimize} disabled={!preview || optimizing}><Dna size={15} />{optimizing ? 'Optimizando…' : 'Ejecutar algoritmo'}</button></div>} />
    <div className="overview-layout"><GeoMap scenario={preview?.scenario ?? null} records={preview?.scenario.mode === 'preloaded' ? records : []} result={coverage ?? null} radiusKm={preview?.scenario.parameters.radius_km ?? 1} />
      <div className="results-rail"><section className="panel"><div className="panel-heading"><h2>Resumen del escenario</h2><MapPinned size={15} className="subtle" /></div><div className="metric-stack">
        <div className="metric-cell"><span className="metric-label">Sitios seleccionados</span><strong className="metric-value sage">{coverage?.selected_site_ids.length ?? '—'}</strong></div>
        <div className="metric-cell"><span className="metric-label">Celdas objetivo</span><strong className="metric-value">{preview?.scenario.targets.length ?? '—'}</strong></div>
        <div className="metric-cell"><span className="metric-label">Celdas cubiertas</span><strong className="metric-value amber">{coverage?.covered_count ?? '—'}</strong></div>
        <div className="metric-cell"><span className="metric-label">Cobertura</span><strong className="metric-value sage">{coverage ? `${coverage.coverage_percentage.toFixed(1)} %` : '—'}</strong></div>
      </div></section><section className="panel"><div className="panel-heading"><h2>Rendimiento del AG</h2></div><div className="panel-body small-list">
        <div className="small-list-row"><span>Mejor fitness</span><strong>{result?.genetic.coverage.fitness ?? '—'}{result ? ' celdas' : ''}</strong></div>
        <div className="small-list-row"><span>Generaciones</span><strong>{result?.genetic.config?.generations ?? '—'}</strong></div>
        <div className="small-list-row"><span>Evaluaciones</span><strong>{result?.genetic.evaluations.toLocaleString('es-PE') ?? '—'}</strong></div>
        <div className="small-list-row"><span>Tiempo</span><strong>{result ? `${result.genetic.elapsed_seconds.toFixed(3)} s` : '—'}</strong></div>
        <div className="small-list-row"><span>Semilla</span><strong>{result?.genetic.seed ?? '—'}</strong></div>
      </div></section><Notice>Observado: registros MINAM. Derivado: celdas objetivo. Experimental: sitios y radio. La selección es una recomendación de cobertura matemática.</Notice></div></div>
    <div className="bottom-grid"><section className="panel"><div className="panel-heading"><h2>Convergencia del algoritmo</h2>{result && <button className="button small ghost" onClick={() => onNavigate('optimization')}>Ver detalle <ArrowRight size={13} /></button>}</div>{result ? <ConvergencePlot history={result.genetic.history} compact /> : <EmptyState icon={<Dna size={22} />} title="Aún no hay una corrida" description="Ejecuta el algoritmo para visualizar el mejor fitness y el promedio por generación." />}</section><section className="panel"><div className="panel-heading"><h2>Resultado y trazabilidad</h2></div>{result ? <div className="panel-body"><div className="small-list"><div className="small-list-row"><span>Escenario</span><strong>{result.scenario.scenario_id ?? 'Manual'}</strong></div><div className="small-list-row"><span>Radio</span><strong>{result.scenario.parameters.radius_km} km</strong></div><div className="small-list-row"><span>Sitios elegidos</span><strong>{coverage?.selected_site_ids.join(', ')}</strong></div></div><div className="inline-actions" style={{ marginTop: 15 }}><button className="button small" onClick={() => downloadJson(result, 'resultado-optimizacion.json')}><Download size={13} />JSON</button><button className="button small" onClick={() => downloadResultCsv(result)}><Download size={13} />CSV</button></div></div> : <EmptyState title="Resultados pendientes" description="Los resultados solo aparecen después de recibir una respuesta calculada por el backend." />}</section></div>
  </>
}
