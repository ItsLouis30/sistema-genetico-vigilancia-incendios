import { useRef, useState } from 'react'
import { FileUp, Plus, Trash2 } from 'lucide-react'
import type { DatasetInfo, ManualDraft, ManualRow, Mode, PreviewResponse, ScenarioInput } from '../../types/api'
import { parsePointCsv } from '../../utils/csv'
import { validateScenario } from '../../utils/validation'
import { GeoMap } from '../maps/GeoMap'
import { Notice, SectionHeading } from '../../components/Layout'

interface Props {
  dataset: DatasetInfo | null; preview: PreviewResponse | null; loading: boolean; onApply: (input: ScenarioInput) => void;
  mode: Mode; setMode: (mode: Mode) => void; manual: ManualDraft; setManual: (draft: ManualDraft) => void;
  k: string; setK: (value: string) => void; radius: string; setRadius: (value: string) => void;
}
export function ScenarioEditor(p: Props) {
  const [errors, setErrors] = useState<string[]>([])
  const [fileTarget, setFileTarget] = useState<keyof ManualDraft>('targets')
  const file = useRef<HTMLInputElement>(null)
  const update = (kind: keyof ManualDraft, index: number, field: keyof ManualRow, value: string) =>
    p.setManual({ ...p.manual, [kind]: p.manual[kind].map((r, i) => i === index ? { ...r, [field]: value } : r) })
  const add = (kind: keyof ManualDraft) => p.setManual({ ...p.manual, [kind]: [...p.manual[kind], { id: '', latitude: '', longitude: '' }] })
  const remove = (kind: keyof ManualDraft, index: number) => p.setManual({ ...p.manual, [kind]: p.manual[kind].filter((_, i) => i !== index) })
  const importCsv = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0]
    if (!selected) return
    try { p.setManual({ ...p.manual, [fileTarget]: parsePointCsv(await selected.text()) }); setErrors([]) }
    catch (error) { setErrors([error instanceof Error ? error.message : 'No se pudo leer el CSV.']) }
    event.target.value = ''
  }
  const apply = () => {
    const result = validateScenario(p.mode, p.manual, p.k, p.radius)
    setErrors(result.errors)
    if (result.value) p.onApply(result.value)
  }
  const validForMap = (r: ManualRow) => r.latitude.trim() && r.longitude.trim() && Number.isFinite(Number(r.latitude)) && Number.isFinite(Number(r.longitude)) && Math.abs(Number(r.latitude)) <= 90 && Math.abs(Number(r.longitude)) <= 180
  const draftPoints = { targets: p.manual.targets.filter(validForMap).map(r => ({ id: r.id, latitude: Number(r.latitude), longitude: Number(r.longitude) })), candidate_sites: p.manual.candidate_sites.filter(validForMap).map(r => ({ id: r.id, latitude: Number(r.latitude), longitude: Number(r.longitude) })) }
  return <>
    <SectionHeading title="Configuración de escenario" description="Define las celdas objetivo, los sitios candidatos y el radio geométrico. La vista previa usa la misma estructura para ambos modos." />
    <div className="scenario-grid"><div className="panel-stack">
      <section className="panel"><div className="panel-heading"><h2>Origen del escenario</h2></div><div className="panel-body">
        <div className="segmented" role="group" aria-label="Modo de entrada"><button className={p.mode === 'preloaded' ? 'active' : ''} aria-pressed={p.mode === 'preloaded'} onClick={() => p.setMode('preloaded')}>Caso Amazonas 2024</button><button className={p.mode === 'manual' ? 'active' : ''} aria-pressed={p.mode === 'manual'} onClick={() => p.setMode('manual')}>Entrada manual</button></div>
        {p.mode === 'preloaded' ? <div className="small-list" style={{ marginTop: 20 }}>
          <div className="small-list-row"><span>Fuente observada</span><strong>MINAM · 2024</strong></div>
          <div className="small-list-row"><span>Registros históricos</span><strong>{p.dataset?.observed_record_count ?? '—'}</strong></div>
          <div className="small-list-row"><span>Celdas derivadas</span><strong>{p.dataset?.target_count ?? '—'}</strong></div>
          <div className="small-list-row"><span>Sitios experimentales</span><strong>{p.dataset?.candidate_count ?? '—'}</strong></div>
          <div className="small-list-row"><span>Versión</span><strong>{p.dataset?.id ?? '—'}</strong></div>
        </div> : <p className="subtle" style={{ fontSize: 11, lineHeight: 1.6 }}>Ingresa coordenadas WGS84 en grados decimales. Los sitios son hipotéticos; su factibilidad territorial no está validada.</p>}
      </div></section>
      <section className="panel"><div className="panel-heading"><h2>Parámetros espaciales</h2></div><div className="panel-body form-grid">
        <div className="field"><label htmlFor="scenario-k">Sitios a seleccionar (K)</label><input id="scenario-k" type="number" min="1" step="1" value={p.k} onChange={e => p.setK(e.target.value)} /><small>Se seleccionan exactamente K sitios.</small></div>
        <div className="field"><label htmlFor="scenario-radius">Radio experimental (km)</label><input id="scenario-radius" type="number" min="0.001" step="0.1" value={p.radius} onChange={e => p.setRadius(e.target.value)} /><small>Distancia geodésica, no visibilidad real.</small></div>
      </div></section>
      {p.mode === 'manual' && (['targets', 'candidate_sites'] as const).map(kind => <section className="panel" key={kind}><div className="panel-heading"><h2>{kind === 'targets' ? 'Sectores objetivo' : 'Sitios candidatos'}</h2><div className="inline-actions"><button className="button small ghost" onClick={() => { setFileTarget(kind); file.current?.click() }}><FileUp size={14} />CSV</button><button className="button small" onClick={() => add(kind)}><Plus size={14} />Agregar</button></div></div>
        <div className="table-scroll"><table className="data-table"><thead><tr><th>ID</th><th>Latitud</th><th>Longitud</th><th></th></tr></thead><tbody>{p.manual[kind].map((row, index) => <tr key={index}><td><input className="id-input" aria-label={`${kind} ${index + 1} ID`} value={row.id} onChange={e => update(kind, index, 'id', e.target.value)} /></td><td><input aria-label={`${kind} ${index + 1} latitud`} value={row.latitude} onChange={e => update(kind, index, 'latitude', e.target.value)} /></td><td><input aria-label={`${kind} ${index + 1} longitud`} value={row.longitude} onChange={e => update(kind, index, 'longitude', e.target.value)} /></td><td><button className="delete-row" aria-label={`Eliminar ${kind} ${index + 1}`} onClick={() => remove(kind, index)}><Trash2 size={14} /></button></td></tr>)}</tbody></table></div>
      </section>)}
      <input ref={file} className="file-input" type="file" accept=".csv,text/csv" onChange={importCsv} aria-label="Importar CSV" />
      {errors.length > 0 && <Notice tone="error"><ul className="error-list">{errors.map((e, i) => <li key={i}>{e}</li>)}</ul></Notice>}
      <button className="button primary" onClick={apply} disabled={p.loading}>{p.loading ? 'Validando escenario…' : 'Validar y aplicar escenario'}</button>
      {p.preview && <Notice>Escenario validado: {p.preview.coverage_summary.target_count} celdas, {p.preview.coverage_summary.candidate_count} candidatos. {p.preview.coverage_summary.individually_coverable_target_count} celdas alcanzables individualmente con el radio actual.</Notice>}
    </div><div className="panel-stack"><GeoMap scenario={p.mode === 'preloaded' ? p.preview?.scenario ?? null : null} draftPoints={p.mode === 'manual' ? draftPoints : null} records={[]} result={null} radiusKm={Number(p.radius) || 1} showRecords={false} /><Notice>CSV: columnas <code>id,latitude,longitude</code> o <code>id,latitud,longitud</code>. Cada tabla se importa por separado.</Notice></div></div>
  </>
}
