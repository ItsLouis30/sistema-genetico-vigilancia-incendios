import { EmptyState, Notice, SectionHeading } from '../components/Layout'
import type { GraphPreviewResponse, OptimizeResponse } from '../types/api'

export function Graph({ graph, result, loading }: { graph: GraphPreviewResponse | null; result: OptimizeResponse | null; loading: boolean }) {
  const sites = graph?.nodes.filter(n => n.kind === 'site') ?? []
  const targets = graph?.nodes.filter(n => n.kind === 'target') ?? []
  const selected = new Set(result?.genetic.coverage.selected_site_ids ?? [])
  const covered = new Set(result?.genetic.coverage.covered_target_ids ?? [])
  const height = Math.max(400, Math.max(sites.length, targets.length) * 36 + 70)
  const y = (index: number, total: number) => 52 + (index + .5) * (height - 100) / total
  return <><SectionHeading title="Grafo bipartito de cobertura" description="Las aristas provienen de la matriz de cobertura del backend. Una arista conecta un candidato con una celda si la distancia geodésica está dentro del radio experimental." />
    {loading ? <Notice>Calculando grafo a partir de la matriz…</Notice> : !graph ? <div className="panel"><EmptyState title="Escenario pendiente" description="Valida un escenario para consultar su grafo de cobertura." /></div> : !graph.available ? <><Notice tone="warning">{graph.reason} {graph.node_count} nodos y {graph.edge_count} aristas. Utiliza el mapa geográfico para este escenario.</Notice><div className="panel" style={{ marginTop: 14 }}><EmptyState title="Vista simplificada" description="El grafo completo se omite para mantener la lectura. Prueba un escenario manual pequeño para explorar nodos y aristas." /></div></> : <section className="panel"><div className="panel-heading"><h2>{graph.node_count} nodos · {graph.edge_count} aristas</h2><span className="subtle micro">Izquierda: candidatos · Derecha: celdas</span></div><div className="graph-frame"><svg className="graph-svg" viewBox={`0 0 800 ${height}`} role="img" aria-label={`Grafo con ${sites.length} sitios, ${targets.length} celdas y ${graph.edge_count} aristas`}>
      <text className="graph-head" x="45" y="30">SITIOS CANDIDATOS</text><text className="graph-head" x="570" y="30">CELDAS OBJETIVO</text>
      {graph.edges.map((e, i) => { const si = sites.findIndex(s => s.id === e.site_id), ti = targets.findIndex(t => t.id === e.target_id); return si < 0 || ti < 0 ? null : <line key={i} x1="190" y1={y(si, sites.length)} x2="570" y2={y(ti, targets.length)} className={selected.has(e.site_id) ? 'selected' : ''} /> })}
      {sites.map((s, i) => <g key={s.key}><circle className={`site ${selected.has(s.id) ? 'selected' : ''}`} cx="190" cy={y(i, sites.length)} r="11" /><text x="45" y={y(i, sites.length) + 4}>{s.id}</text></g>)}
      {targets.map((t, i) => <g key={t.key}><circle className={`target ${covered.has(t.id) ? 'covered' : ''}`} cx="570" cy={y(i, targets.length)} r="9" /><text x="590" y={y(i, targets.length) + 4}>{t.id}</text></g>)}
    </svg></div><div className="results-note">Verde: sitio elegido y sus conexiones. Ámbar: celda cubierta. El grafo explica relaciones de cobertura, sin cambiar el fitness.</div></section>}
  </>
}
