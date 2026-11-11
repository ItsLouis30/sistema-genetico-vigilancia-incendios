import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { Circle, CircleMarker, MapContainer, Marker, Popup, TileLayer, ZoomControl, useMap, useMapEvents } from 'react-leaflet'
import { divIcon, latLngBounds } from 'leaflet'
import { Layers3, RotateCw } from 'lucide-react'
import type { HistoricalRecord, Point, Scenario, CoverageResult } from '../../types/api'

const color = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

function FitPoints({ points }: { points: Point[] }) {
  const map = useMap()
  const key = points.map(p => `${p.id}:${p.latitude}:${p.longitude}`).join('|')
  useEffect(() => {
    if (points.length) map.fitBounds(latLngBounds(points.map(p => [p.latitude, p.longitude])), { padding: [36, 36], maxZoom: 10 })
  }, [map, key])
  return null
}

function HistoricalLayer({ records }: { records: HistoricalRecord[] }) {
  const map = useMapEvents({ zoomend: () => setZoom(map.getZoom()) })
  const [zoom, setZoom] = useState(map.getZoom())
  const amber = color('--color-amber')
  const groups = useMemo(() => {
    if (zoom >= 11) return records.map(record => ({ id: String(record.object_id), latitude: record.latitude, longitude: record.longitude, count: 1, date: record.recorded_date }))
    const buckets = new Map<string, { latitude: number; longitude: number; count: number; id: string }>()
    const cell = zoom < 9 ? 110 : 76
    records.forEach(record => {
      const point = map.project([record.latitude, record.longitude], zoom)
      const key = `${Math.floor(point.x / cell)}:${Math.floor(point.y / cell)}`
      const bucket = buckets.get(key) ?? { id: key, latitude: 0, longitude: 0, count: 0 }
      bucket.latitude += record.latitude
      bucket.longitude += record.longitude
      bucket.count += 1
      buckets.set(key, bucket)
    })
    return [...buckets.values()].map(bucket => ({ ...bucket, latitude: bucket.latitude / bucket.count, longitude: bucket.longitude / bucket.count, date: null }))
  }, [records, zoom, map])
  return <>{groups.map(group => group.count > 1 ? <Marker key={group.id} position={[group.latitude, group.longitude]}
    icon={divIcon({ className: 'record-cluster', html: `<span>${group.count}</span>`, iconSize: [32, 32], iconAnchor: [16, 16] })}
    eventHandlers={{ click: () => map.setView([group.latitude, group.longitude], Math.min(zoom + 2, 11)) }}>
    <Popup>{group.count} registros históricos MINAM agrupados visualmente. No equivalen necesariamente a incendios independientes.</Popup>
  </Marker> : <CircleMarker key={group.id} center={[group.latitude, group.longitude]} radius={3.5}
    pathOptions={{ color: amber, fillColor: amber, fillOpacity: .9, weight: 0 }}>
    <Popup>Registro histórico MINAM{group.date ? ` · ${group.date}` : ''}</Popup>
  </CircleMarker>)}</>
}

function TargetLayer({ targets, covered, hasResult }: { targets: Point[]; covered: Set<string>; hasResult: boolean }) {
  const map = useMapEvents({ zoomend: () => setZoom(map.getZoom()) })
  const [zoom, setZoom] = useState(map.getZoom())
  const blue = color('--color-slateblue'), sage = color('--color-sage')
  const groups = useMemo(() => {
    if (zoom >= 9) return targets.map(target => ({ id: target.id, latitude: target.latitude, longitude: target.longitude, ids: [target.id] }))
    const buckets = new Map<string, { latitude: number; longitude: number; ids: string[]; id: string }>()
    targets.forEach(target => {
      const point = map.project([target.latitude, target.longitude], zoom)
      const key = `${Math.floor(point.x / 82)}:${Math.floor(point.y / 82)}`
      const bucket = buckets.get(key) ?? { id: key, latitude: 0, longitude: 0, ids: [] }
      bucket.latitude += target.latitude
      bucket.longitude += target.longitude
      bucket.ids.push(target.id)
      buckets.set(key, bucket)
    })
    return [...buckets.values()].map(bucket => ({ ...bucket, latitude: bucket.latitude / bucket.ids.length, longitude: bucket.longitude / bucket.ids.length }))
  }, [targets, zoom, map])
  return <>{groups.map(group => {
    const coveredCount = group.ids.filter(id => covered.has(id)).length
    const allCovered = hasResult && coveredCount === group.ids.length
    return group.ids.length > 1 ? <Marker key={group.id} position={[group.latitude, group.longitude]}
      icon={divIcon({ className: `target-cluster ${allCovered ? 'covered' : ''}`, html: `<span>${group.ids.length}</span>`, iconSize: [29, 29], iconAnchor: [14, 14] })}
      eventHandlers={{ click: () => map.setView([group.latitude, group.longitude], Math.min(zoom + 2, 9)) }}>
      <Popup>{group.ids.length} celdas objetivo agrupadas visualmente.{hasResult ? ` ${coveredCount} cubiertas geométricamente.` : ''} Acerca el mapa para verlas por separado.</Popup>
    </Marker> : <CircleMarker key={group.id} center={[group.latitude, group.longitude]} radius={4}
      pathOptions={{ color: allCovered ? sage : blue, fillColor: allCovered ? sage : blue, fillOpacity: allCovered ? .8 : .18, weight: 1.5 }}>
      <Popup><strong>{group.id}</strong><br />{hasResult ? allCovered ? 'Cubierta geométricamente' : 'No cubierta' : 'Sin optimización'}</Popup>
    </CircleMarker>
  })}</>
}

interface Props {
  scenario: Scenario | null
  draftPoints?: { targets: Point[]; candidate_sites: Point[] } | null
  records: HistoricalRecord[]
  result: CoverageResult | null
  radiusKm: number
  showRecords?: boolean
  overlay?: ReactNode
}
export function GeoMap({ scenario, draftPoints, records, result, radiusKm, showRecords = true, overlay }: Props) {
  const [layers, setLayers] = useState({ history: true, targets: true, candidates: false, radius: true })
  const isManualDraft = !!draftPoints
  useEffect(() => { if (isManualDraft) setLayers(current => ({ ...current, candidates: true })) }, [isManualDraft])
  const [layersOpen, setLayersOpen] = useState(false)
  const [tileFailed, setTileFailed] = useState(false)
  const [tileKey, setTileKey] = useState(0)
  const targets = scenario?.targets ?? draftPoints?.targets ?? []
  const sites = scenario?.candidate_sites ?? draftPoints?.candidate_sites ?? []
  const selected = useMemo(() => new Set(result?.selected_site_ids ?? []), [result])
  const covered = useMemo(() => new Set(result?.covered_target_ids ?? []), [result])
  const sage = color('--color-sage'), blue = color('--color-slateblue')
  const toggles: { key: keyof typeof layers; label: string }[] = [
    ...(showRecords && records.length ? [{ key: 'history' as const, label: 'Registros MINAM' }] : []),
    { key: 'targets', label: 'Celdas objetivo' },
    { key: 'candidates', label: 'Todos los candidatos' }, { key: 'radius', label: 'Radios seleccionados' },
  ]
  return <div className="map-frame" aria-label="Mapa geográfico del escenario">
    <MapContainer center={[-6.3, -77.8]} zoom={7} zoomControl={false} scrollWheelZoom={false}>
      <ZoomControl position="bottomright" />
      <TileLayer key={tileKey} attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>'
        url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" maxZoom={19}
        eventHandlers={{ tileerror: () => setTileFailed(true), tileload: () => setTileFailed(false) }} />
      <FitPoints points={[...targets, ...sites]} />
      {showRecords && layers.history && <HistoricalLayer records={records} />}
      {layers.targets && <TargetLayer targets={targets} covered={covered} hasResult={!!result} />}
      {layers.radius && result && sites.filter(s => selected.has(s.id)).map(s => <Circle key={`r-${s.id}`} center={[s.latitude, s.longitude]} radius={radiusKm * 1000}
        pathOptions={{ color: sage, fillColor: sage, fillOpacity: .08, weight: 1 }} />)}
      {sites.filter(s => selected.has(s.id) || layers.candidates).map(s => <CircleMarker key={s.id} center={[s.latitude, s.longitude]} radius={selected.has(s.id) ? 7 : 4}
        pathOptions={{ color: selected.has(s.id) ? sage : blue, fillColor: selected.has(s.id) ? sage : blue, fillOpacity: selected.has(s.id) ? 1 : .7, weight: selected.has(s.id) ? 2 : 1 }}>
        <Popup><strong>{s.id}</strong><br />{s.data_kind === 'manual' ? 'Candidato ingresado' : 'Candidato experimental'}<br />{selected.has(s.id) ? 'Seleccionado por AG' : 'No seleccionado'}</Popup>
      </CircleMarker>)}
    </MapContainer>
    {overlay && <div className="map-context">{overlay}</div>}
    <div className="map-tools"><button type="button" className="map-tool-button" aria-expanded={layersOpen} aria-label="Abrir controles de capas" onClick={() => setLayersOpen(!layersOpen)}><Layers3 size={16} /><span>Capas</span></button>
      {layersOpen && <div className="map-layer-menu" aria-label="Capas del mapa">{toggles.map(t => <label key={t.key}><input type="checkbox" checked={layers[t.key]} onChange={() => setLayers(v => ({ ...v, [t.key]: !v[t.key] }))} />{t.label}</label>)}</div>}</div>
    <div className="map-legend">{records.length > 0 && <span><i className="legend-dot amber" />Histórico</span>}<span><i className="legend-dot outline" />Celda</span><span><i className="legend-dot" />Candidato</span><span><i className="legend-dot sage" />Seleccionado</span></div>
    {tileFailed && <div className="map-offline" role="alert">Mapa base no disponible. Los puntos siguen visibles sobre el plano oscuro. <button type="button" onClick={() => { setTileFailed(false); setTileKey(v => v + 1) }}><RotateCw size={13} />Reintentar</button></div>}
  </div>
}
