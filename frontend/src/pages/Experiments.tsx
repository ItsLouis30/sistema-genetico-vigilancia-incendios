import { useState } from 'react'
import Plot from 'react-plotly.js'
import { Play } from 'lucide-react'
import { EmptyState, Notice, SectionHeading } from '../components/Layout'
import type { ExperimentRun, FourRunsResponse } from '../types/api'

const palette = ['--color-sage', '--color-amber', '--color-slateblue', '--color-warning']
const css = (key: string) => getComputedStyle(document.documentElement).getPropertyValue(key).trim()
const number = (value: number) => value.toLocaleString('es-PE')
const label = (value: string) => value === 'base' ? 'Base' : value === 'population_size' ? 'Más población' : value === 'mutation_probability' ? 'Más mutación' : 'Más generaciones'
const firstBest = (run: ExperimentRun) => run.result.history.find(h => h.best_fitness === run.result.coverage.fitness)

function interpretation(result: FourRunsResponse): string {
  const scores = result.runs.map(run => run.result.coverage.fitness)
  const best = Math.max(...scores), worst = Math.min(...scores)
  const winners = result.runs.filter(run => run.result.coverage.fitness === best)
  const sets = new Set(result.runs.map(run => [...run.result.coverage.selected_site_ids].sort().join('|')))
  const quality = best === worst
    ? `Las cuatro corridas empatan en ${best} celdas; aumentar recursos no mejoró la cobertura final con esta semilla.`
    : `La cobertura varía de ${worst} a ${best} celdas; ${winners.length === 1 ? `la corrida ${winners[0].run_number} obtuvo` : `las corridas ${winners.map(run => run.run_number).join(', ')} obtuvieron`} el valor más alto.`
  const versusGreedy = best > result.greedy.coverage.fitness
    ? `La mejor corrida supera al voraz por ${best - result.greedy.coverage.fitness} ${best - result.greedy.coverage.fitness === 1 ? 'celda' : 'celdas'}.`
    : best === result.greedy.coverage.fitness ? 'La mejor corrida iguala al voraz.' : 'El voraz supera a las cuatro corridas.'
  const exact = result.exact ? ` El óptimo exacto disponible es ${result.exact.coverage.fitness}.` : ' La respuesta no incluye óptimo exacto para esta instancia.'
  const sites = sets.size > 1 ? ' Las ubicaciones elegidas difieren entre corridas.' : ' Las cuatro corridas eligieron las mismas ubicaciones.'
  return `${quality} ${versusGreedy}${exact}${sites} Una semilla por configuración no permite concluir superioridad estadística.`
}

export function Experiments({ result, onRun, running, ready }: { result: FourRunsResponse | null; onRun: () => void; running: boolean; ready: boolean }) {
  const [axis, setAxis] = useState<'generation' | 'evaluations'>('generation')
  const [showMean, setShowMean] = useState(false)
  const runs = result?.runs ?? []
  const scores = runs.map(run => run.result.coverage.fitness)
  const scoreCounts = new Map(scores.map(score => [score, scores.filter(value => value === score).length]))
  const best = scores.length ? Math.max(...scores) : 0
  const worst = scores.length ? Math.min(...scores) : 0
  const winnerCount = runs.filter(run => run.result.coverage.fitness === best).length
  const total = result?.scenario.targets.length ?? 0
  const evaluations = runs.map(run => run.result.evaluations)
  const commonSites = runs.length === 4 ? runs[0].result.coverage.selected_site_ids.filter(id => runs.every(run => run.result.coverage.selected_site_ids.includes(id))) : []
  const traces = runs.flatMap((run, index) => {
    const history = run.result.history
    const x = history.map(record => record[axis])
    return [{ x, y: history.map(record => record.best_fitness), type: 'scatter' as const,
      mode: 'lines' as const, name: `Corrida ${run.run_number}`,
      line: { color: css(palette[index]), width: 2.5 } },
    ...(showMean ? [{ x, y: history.map(record => record.mean_fitness), type: 'scatter' as const,
      mode: 'lines' as const, name: `Promedio ${run.run_number}`,
      line: { color: css(palette[index]), width: 1.4, dash: 'dot' as const } }] : [])]
  })
  return <>
    <SectionHeading title="Cuatro corridas experimentales" description="Se mantiene el mismo escenario, K y radio. Cada corrida modifica un parámetro genético frente a la base." action={<button className="button primary" disabled={!ready || running} onClick={onRun}><Play size={15} />{running ? 'Ejecutando cuatro corridas…' : 'Ejecutar cuatro corridas'}</button>} />
    {!result ? <div className="panel"><EmptyState title="Sin corridas registradas" description="Ejecuta el experimento. El backend devolverá cuatro resultados calculados para el escenario activo, con la misma semilla." /></div> : <>
      <div className="experiment-context">{result.scenario.mode === 'preloaded' ? 'Amazonas 2024 · caso precargado' : 'Escenario manual'} <span>·</span> K = {result.scenario.parameters.k} <span>·</span> radio = {result.scenario.parameters.radius_km} km <span>·</span> {total} celdas objetivo <span>·</span> {result.scenario.candidate_sites.length} sitios candidatos</div>
      <section className="experiment-highlights" aria-label="Resumen de las cuatro corridas">
        <div><span>Mejor cobertura</span><strong>{best} <small>/ {total} celdas</small></strong><p>{total ? (100 * best / total).toFixed(1) : '0.0'} % geométrico</p></div>
        <div><span>Variación entre corridas</span><strong>{best - worst} <small>{best - worst === 1 ? 'celda' : 'celdas'}</small></strong><p>{winnerCount === 4 ? 'Empate de las cuatro' : `${winnerCount} ${winnerCount === 1 ? 'corrida alcanza' : 'corridas alcanzan'} el máximo`}</p></div>
        <div><span>Costo computacional</span><strong>{number(Math.min(...evaluations))}–{number(Math.max(...evaluations))}</strong><p>evaluaciones completas del AG</p></div>
      </section>
      <section className="experiment-interpretation" aria-label="Interpretación de los resultados"><h2>Qué muestran estos resultados</h2><p>{interpretation(result)}</p><p className="experiment-references">Referencias: aleatorio {result.random.coverage.fitness} · voraz {result.greedy.coverage.fitness}{result.exact ? ` · exacto ${result.exact.coverage.fitness}` : ''} celdas.</p></section>
      <section className="panel experiment-chart"><div className="panel-heading"><h2>Convergencia comparada</h2><div className="experiment-chart-controls" role="group" aria-label="Controles de convergencia"><button type="button" className={axis === 'generation' ? 'active' : ''} aria-pressed={axis === 'generation'} onClick={() => setAxis('generation')}>Por generación</button><button type="button" className={axis === 'evaluations' ? 'active' : ''} aria-pressed={axis === 'evaluations'} onClick={() => setAxis('evaluations')}>Por evaluaciones</button><label><input type="checkbox" checked={showMean} onChange={event => setShowMean(event.target.checked)} />Promedio</label></div></div>
        <div className="plot-wrap"><Plot data={traces} layout={{ autosize: true, height: 245, margin: { l: 50, r: 16, t: 10, b: 42 }, paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)', font: { color: css('--color-muted'), family: 'Manrope, sans-serif', size: 10 }, xaxis: { title: { text: axis === 'generation' ? 'Generación' : 'Evaluaciones completas' }, gridcolor: css('--color-line') }, yaxis: { title: { text: 'Celdas cubiertas' }, gridcolor: css('--color-line'), rangemode: 'tozero' }, legend: { orientation: 'h', y: 1.18 } }} config={{ responsive: true, displayModeBar: false }} useResizeHandler style={{ width: '100%', height: 245 }} /></div>
        <p className="experiment-chart-note">Cada punto registra el mejor fitness acumulado al cierre de una generación. El promedio describe la población de esa generación.</p>
      </section>
      <section className="panel experiment-table"><div className="panel-heading"><h2>Detalle técnico</h2><span className="subtle micro">Misma semilla; diferente consumo de evaluaciones</span></div><div className="table-scroll"><table className="data-table"><thead><tr><th>Corrida</th><th>Cambio</th><th>Pob.</th><th>Gen.</th><th>Mutación</th><th>Semilla</th><th>Cobertura</th><th>Primera vez</th><th>Evaluaciones</th><th>Tiempo</th></tr></thead><tbody>{runs.map(run => {
          const first = firstBest(run), tied = (scoreCounts.get(run.result.coverage.fitness) ?? 0) > 1
          return <tr key={run.run_number}><td><strong>#{run.run_number}</strong></td><td>{label(run.changed_parameter)}</td><td>{run.result.config?.population_size}</td><td>{run.result.config?.generations}</td><td>{run.result.config?.mutation_probability}</td><td>{run.result.seed}</td><td><strong>{run.result.coverage.fitness}/{run.result.coverage.total_targets}</strong><small className="experiment-cell-note">{run.result.coverage.coverage_percentage.toFixed(1)} % {tied ? '· Empate' : ''}</small></td><td>{first ? `Gen. ${first.generation}` : '—'}<small className="experiment-cell-note">{first ? `≤ ${number(first.evaluations)} eval.` : 'sin historial'}</small></td><td>{number(run.result.evaluations)}</td><td>{run.result.elapsed_seconds.toFixed(3)} s</td></tr>
        })}</tbody></table></div><p className="experiment-chart-note">«≤ evaluaciones» es el total al cierre de la primera generación donde se observa el mejor fitness; no identifica la evaluación exacta dentro de esa generación. El tiempo puede variar entre equipos y ejecuciones.</p></section>
      <section className="panel experiment-sites"><div className="panel-heading"><h2>Ubicaciones elegidas</h2><span className="subtle micro">{commonSites.length} sitios compartidos por las cuatro corridas</span></div><div className="experiment-site-grid">{runs.map((run, index) => <div key={run.run_number}><h3><i style={{ background: css(palette[index]) }} />Corrida {run.run_number} · {run.result.coverage.selected_site_ids.length} sitios</h3><div>{run.result.coverage.selected_site_ids.map(id => <span className={commonSites.includes(id) ? 'common' : ''} key={id}>{id}</span>)}</div></div>)}</div><p className="experiment-chart-note">Un empate en cobertura puede corresponder a conjuntos de sitios distintos. Los sitios compartidos aparecen resaltados.</p></section>
      <div className="experiment-caution"><Notice>Estas corridas son demostrativas. Comparar una sola semilla no establece superioridad estadística; más población o generaciones también aumenta las evaluaciones.</Notice></div>
    </>}
  </>
}
