import { EmptyState, SectionHeading } from '../components/Layout'
import type { OptimizeResponse, FourRunsResponse } from '../types/api'
import { downloadJson } from '../utils/download'

export interface SavedRun { id: string; at: string; kind: 'optimización' | 'cuatro corridas'; data: OptimizeResponse | FourRunsResponse }
export function History({ entries, onClear }: { entries: SavedRun[]; onClear: () => void }) {
  return <><SectionHeading title="Historial de ejecuciones" description="Resultados reales guardados en este navegador, junto con escenario, trazabilidad, configuración y semilla. No se envían a un servidor." action={entries.length ? <button className="button danger" onClick={onClear}>Borrar historial local</button> : undefined} />
    {!entries.length ? <div className="panel"><EmptyState title="Sin ejecuciones guardadas" description="Las optimizaciones y corridas completadas aparecerán aquí automáticamente." /></div> : <section className="panel"><div className="table-scroll"><table className="data-table"><thead><tr><th>Fecha local</th><th>Tipo</th><th>Escenario</th><th>Hash del escenario</th><th>Resultado</th><th>Exportar</th></tr></thead><tbody>{entries.map(e => <tr key={e.id}><td>{new Date(e.at).toLocaleString('es-PE')}</td><td>{e.kind}</td><td>{e.data.scenario.scenario_id ?? 'Manual'}</td><td title={e.data.trace.scenario_sha256}><code>{e.data.trace.scenario_sha256.slice(0, 12)}…</code></td><td>{e.kind === 'optimización' ? (e.data as OptimizeResponse).genetic.coverage.fitness : (e.data as FourRunsResponse).runs.map(r => r.result.coverage.fitness).join(' / ')} celdas</td><td><button className="button small" onClick={() => downloadJson(e.data, `${e.kind}-${e.id}.json`)}>JSON</button></td></tr>)}</tbody></table></div></section>}
  </>
}
