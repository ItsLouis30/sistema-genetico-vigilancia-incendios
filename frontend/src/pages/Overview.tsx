import { useEffect, useState } from 'react'
import { ArrowUpRight, ChevronDown, Download, Dna, Settings2 } from 'lucide-react'
import { ConvergencePlot } from '../components/ConvergencePlot'
import { GeoMap } from '../features/maps/GeoMap'
import type { GAConfig, HistoricalRecord, OptimizeResponse, PreviewResponse } from '../types/api'
import { downloadJson, downloadResultCsv } from '../utils/download'

interface Props {
  preview: PreviewResponse | null
  records: HistoricalRecord[]
  result: OptimizeResponse | null
  onNavigate: (page: 'scenario' | 'optimization' | 'comparison') => void
  onOpenScenario: () => void
  onOptimize: () => void
  optimizing: boolean
  k: string; setK: (value: string) => void
  radius: string; setRadius: (value: string) => void
  ga: Record<keyof GAConfig, string>; setGa: (draft: Record<keyof GAConfig, string>) => void
}
export function Overview({ preview, records, result, onNavigate, onOpenScenario, onOptimize, optimizing, k, setK, radius, setRadius, ga, setGa }: Props) {
  const [settingsOpen, setSettingsOpen] = useState(!result)
  useEffect(() => { setSettingsOpen(!result) }, [result])
  const scenario = preview?.scenario
  const coverage = result?.genetic.coverage
  const hasPendingChanges = !!result && (k !== String(result.scenario.parameters.k)
    || Number(radius) !== result.scenario.parameters.radius_km
    || Object.entries(ga).some(([key, value]) => Number(value) !== result.genetic.config?.[key as keyof GAConfig]))
  const changeGa = (field: keyof GAConfig, value: string) => setGa({ ...ga, [field]: value })
  return <>
    <div className="workspace">
      <section className="geo-stage" aria-label="Mapa de cobertura">
        <GeoMap scenario={scenario ?? null} records={scenario?.mode === 'preloaded' ? records : []}
          result={coverage ?? null} radiusKm={scenario?.parameters.radius_km ?? 1}
          overlay={<><span className="map-context-source">{scenario?.mode === 'manual' ? 'Escenario manual' : 'Amazonas · 2024'}</span>
            <h1>Cobertura forestal</h1><p>Vigilancia exploratoria ante incendios</p></>} />
      </section>
      <aside className="insight-panel" aria-label="Resultados de cobertura">
        <div className="insight-head"><div><h2>{scenario?.mode === 'manual' ? scenario.scenario_id ?? 'Escenario manual' : 'Amazonas 2024'}</h2>
          <p>{scenario?.mode === 'manual' ? 'Coordenadas ingresadas' : `MINAM · ${records.length || '—'} registros observados`}</p></div>
          <button className="insight-icon-button" aria-label="Editar datos del escenario" title="Editar datos del escenario" onClick={onOpenScenario}><Settings2 size={17} /></button>
        </div>
        {coverage && <div className="coverage-hero"><span>Cobertura geométrica obtenida</span><strong>{coverage.coverage_percentage.toFixed(1)}%</strong>
          <div className="coverage-track" aria-hidden="true"><i style={{ width: `${coverage.coverage_percentage}%` }} /></div>
          <p>{coverage.covered_count} de {coverage.total_targets} celdas distintas cubiertas.</p></div>}
        <div className="input-guide"><p>{coverage ? 'Puedes ajustar y volver a ejecutar.' : 'Define los parámetros y ejecuta. El mapa y la convergencia se actualizarán aquí.'}</p>
          <button type="button" onClick={onOpenScenario}>Editar origen, sectores y candidatos <ArrowUpRight size={13} /></button></div>
        <div className="quick-config"><button className="quick-config-toggle" type="button" aria-expanded={settingsOpen} onClick={() => setSettingsOpen(!settingsOpen)}><span>Parámetros de esta corrida</span><ChevronDown size={16} /></button>
          {settingsOpen ? <div className="quick-config-fields">
            <div className="field"><label htmlFor="quick-k">Ubicaciones a elegir (K)</label><input id="quick-k" type="number" min="1" step="1" value={k} onChange={e => setK(e.target.value)} /><small>Exactamente K sitios del conjunto candidato.</small></div>
            <div className="field"><label htmlFor="quick-radius">Radio geométrico (km)</label><input id="quick-radius" type="number" min="0.001" step="0.1" value={radius} onChange={e => setRadius(e.target.value)} /><small>Alcance experimental por sitio, no visibilidad.</small></div>
            <div className="field"><label htmlFor="quick-population">Población del AG</label><input id="quick-population" type="number" min="4" step="1" value={ga.population_size} onChange={e => changeGa('population_size', e.target.value)} /></div>
            <div className="field"><label htmlFor="quick-generations">Generaciones</label><input id="quick-generations" type="number" min="1" step="1" value={ga.generations} onChange={e => changeGa('generations', e.target.value)} /></div>
            <div className="field"><label htmlFor="quick-mutation">Mutación por gen</label><input id="quick-mutation" type="number" min="0" max="1" step="0.01" value={ga.mutation_probability} onChange={e => changeGa('mutation_probability', e.target.value)} /><small>Probabilidad de invertir cada bit (0–1).</small></div>
            <div className="field"><label htmlFor="quick-seed">Semilla</label><input id="quick-seed" type="number" min="0" step="1" value={ga.seed} onChange={e => changeGa('seed', e.target.value)} /><small>Repite la misma secuencia aleatoria.</small></div>
            <details className="advanced-config"><summary>Más ajustes del AG</summary><div className="field"><label htmlFor="quick-crossover">Cruzamiento (0–1)</label><input id="quick-crossover" type="number" min="0" max="1" step="0.01" value={ga.crossover_probability} onChange={e => changeGa('crossover_probability', e.target.value)} /></div><div className="field"><label htmlFor="quick-tournament">Tamaño de torneo</label><input id="quick-tournament" type="number" min="2" step="1" value={ga.tournament_size} onChange={e => changeGa('tournament_size', e.target.value)} /></div><div className="field"><label htmlFor="quick-elite">Élite</label><input id="quick-elite" type="number" min="1" step="1" value={ga.elite_count} onChange={e => changeGa('elite_count', e.target.value)} /></div></details>
          </div> : <p className="quick-config-summary">K {k || '—'} · {radius || '—'} km · {ga.population_size || '—'} individuos · {ga.generations || '—'} generaciones</p>}</div>
        {hasPendingChanges && <p className="pending-changes" role="status">Hay cambios sin ejecutar. El mapa y los resultados corresponden a la última corrida.</p>}
        <button className="button primary run-button" onClick={() => onOptimize()} disabled={!preview || optimizing}><Dna size={16} />{optimizing ? 'Calculando cobertura…' : coverage ? 'Volver a ejecutar y actualizar mapa' : 'Ejecutar y actualizar mapa'}</button>
        <dl className="scenario-facts"><div><dt>Celdas objetivo</dt><dd>{scenario?.targets.length ?? '—'}</dd></div><div><dt>Sitios candidatos</dt><dd>{scenario?.candidate_sites.length ?? '—'}</dd></div></dl>
        {result ? <div className="run-summary"><div className="run-summary-head"><h3>Última ejecución</h3><button onClick={() => onNavigate('optimization')} aria-label="Ver detalle de la ejecución"><ArrowUpRight size={17} /></button></div>
          <dl><div><dt>Fitness</dt><dd>{coverage?.fitness} {coverage?.fitness === 1 ? 'celda' : 'celdas'}</dd></div><div><dt>Generaciones</dt><dd>{result.genetic.config?.generations}</dd></div><div><dt>Evaluaciones</dt><dd>{result.genetic.evaluations.toLocaleString('es-PE')}</dd></div><div><dt>Tiempo</dt><dd>{result.genetic.elapsed_seconds.toFixed(3)} s</dd></div></dl>
          <p className="baseline-summary">Referencia: aleatorio {result.random.coverage.fitness} · voraz {result.greedy.coverage.fitness}{result.exact ? ` · exacto ${result.exact.coverage.fitness}` : ''} celdas. <button onClick={() => onNavigate('comparison')}>Comparar métodos</button></p>
          <div className="result-actions"><button onClick={() => downloadJson(result, 'resultado-optimizacion.json')}><Download size={13} />JSON</button><button onClick={() => downloadResultCsv(result)}><Download size={13} />CSV</button></div>
        </div> : <p className="insight-empty">Salida esperada: sitios seleccionados, celdas cubiertas, porcentaje, fitness, curva de convergencia y comparación con métodos base.</p>}
        <p className="interpretation-note">La cobertura indica distancia geométrica. No demuestra visibilidad, detección ni incendios evitados.</p>
      </aside>
    </div>
    <div className="analysis-band"><section className="analysis-plot"><div className="analysis-heading"><h2>Convergencia</h2><span>{result ? `Semilla ${result.genetic.seed}` : 'Sin corrida'}</span></div>
      {result ? <ConvergencePlot history={result.genetic.history} compact /> : <p className="analysis-empty">El mejor fitness y el promedio se trazarán al ejecutar el algoritmo.</p>}</section>
      <section className="analysis-selection"><div className="analysis-heading"><h2>Sitios seleccionados</h2><span>{coverage ? `${coverage.selected_site_ids.length} de ${scenario?.candidate_sites.length}` : 'Pendiente'}</span></div>
        {coverage ? <div className="selected-list">{coverage.selected_site_ids.map(id => <span key={id}>{id}</span>)}</div> : <p className="analysis-empty">La selección exacta de K ubicaciones aparecerá después de la optimización.</p>}
        <p className="analysis-caption">Observado: registros MINAM · Derivado: celdas · Experimental: sitios y radio</p>
      </section></div>
  </>
}
