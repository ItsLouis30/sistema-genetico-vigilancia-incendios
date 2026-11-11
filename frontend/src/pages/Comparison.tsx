import { EmptyState, Notice, SectionHeading } from '../components/Layout'
import type { OptimizeResponse, OptimizationResult } from '../types/api'

export function Comparison({ result }: { result: OptimizeResponse | null }) {
  const rows: { label: string; value: OptimizationResult | null; color: string }[] = result ? [
    { label: 'Algoritmo genético', value: result.genetic, color: '' },
    { label: 'Aleatoria factible', value: result.random, color: 'blue' },
    { label: 'Voraz marginal', value: result.greedy, color: 'amber' },
    { label: 'Exacta', value: result.exact, color: '' },
  ] : []
  return <><SectionHeading title="Comparación de métodos" description="Los métodos usan el mismo escenario y la misma matriz de cobertura. La solución exacta solo se calcula cuando el tamaño combinatorio lo permite." />
    {!result ? <div className="panel"><EmptyState title="Sin comparación disponible" description="Ejecuta una optimización. El backend calculará el AG, la selección aleatoria y la heurística voraz sobre el mismo escenario." /></div> : <><section className="panel"><div className="panel-heading"><h2>Resultados calculados</h2><span className="subtle micro">Fitness: celdas distintas cubiertas</span></div><div className="table-scroll"><table className="data-table"><thead><tr><th>Método</th><th>Cobertura</th><th>Celdas</th><th>Sitios</th><th>Evaluaciones</th><th>Tiempo</th></tr></thead><tbody>{rows.map(row => <tr key={row.label}><td><strong>{row.label}</strong>{row.value && <div className={`comparison-bar ${row.color}`} style={{ marginTop: 8, minWidth: 110 }}><span style={{ width: `${row.value.coverage.coverage_percentage}%` }} /></div>}</td><td>{row.value ? `${row.value.coverage.coverage_percentage.toFixed(1)} %` : 'No disponible'}</td><td>{row.value?.coverage.covered_count ?? '—'}</td><td>{row.value?.coverage.selected_site_ids.length ?? '—'}</td><td>{row.value?.evaluations.toLocaleString('es-PE') ?? '—'}</td><td>{row.value ? `${row.value.elapsed_seconds.toFixed(3)} s` : '—'}</td></tr>)}</tbody></table></div></section>
      <div className="bottom-grid"><section className="panel"><div className="panel-heading"><h2>Diferencias entre soluciones</h2></div><div className="panel-body small-list">{rows.filter(r => r.value).map(row => <div className="small-list-row" key={row.label}><span>{row.label}</span><strong>{row.value!.coverage.selected_site_ids.join(', ')}</strong></div>)}</div></section><Notice>Más cobertura indica mejor valor del objetivo definido. El tiempo y las evaluaciones muestran el costo computacional; no se presupone que el AG supere a los métodos de referencia.</Notice></div></>}
  </>
}
