import { useEffect, useMemo, useState } from 'react'
import { Circle, CircleMarker, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet'
import { latLngBounds } from 'leaflet'
import type { HistoricalRecord, Point, Scenario, CoverageResult } from '../../types/api'

const color = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

function FitPoints({ points }: { points: Point[] }) {
  const map = useMap()
  const key = points.map(p => p.id).join('|')
  useEffect(() => {
    if (points.length) map.fitBounds(latLngBounds(points.map(p => [p.latitude, p.longitude])), { padding: [28, 28], maxZoom: 10 })
  }, [map, key])
  return null
}

interface Props { scenario: Scenario | null; draftPoints?: { targets: Point[]; candidate_sites: Point[] } | null; records: HistoricalRecord[]; result: CoverageResult | null; radiusKm: number; showRecords?: boolean }
export function GeoMap({ scenario, draftPoints, records, result, radiusKm, showRecords = true }: Props) {
  const [layers, setLayers] = useState({ history: true, targets: true, candidates: true, radius: true })
  const [tileFailed, setTileFailed] = useState(false)
  const targets = scenario?.targets ?? draftPoints?.targets ?? []
  const sites = scenario?.candidate_sites ?? draftPoints?.candidate_sites ?? []
  const selected = useMemo(() => new Set(result?.selected_site_ids ?? []), [result])
  const covered = useMemo(() => new Set(result?.covered_target_ids ?? []), [result])
  const sage = color('--color-sage'), amber = color('--color-amber'), blue = color('--color-slateblue')
  const toggles: { key: keyof typeof layers; label: string }[] = [
    { key: 'history', label: 'Históricos' }, { key: 'targets', label: 'Celdas' },
    { key: 'candidates', label: 'Sitios' }, { key: 'radius', label: 'Radios' },
  ]
  return <div className="map-frame" aria-label="Mapa geográfico del escenario">
    <MapContainer center={[-6.3, -77.8]} zoom={7} zoomControl={true} scrollWheelZoom={false}>
      <TileLayer attribution='&copy; OpenStreetMap &copy; CARTO' url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png" eventHandlers={{ tileerror: () => setTileFailed(true) }} />
      <FitPoints points={[...targets, ...sites]} />
      {showRecords && layers.history && records.map(r => <CircleMarker key={r.object_id} center={[r.latitude, r.longitude]} radius={2.5} pathOptions={{ color: amber, fillColor: amber, fillOpacity: .65, weight: 0 }}><Popup>Registro MINAM #{r.object_id}{r.recorded_date ? ` · ${r.recorded_date}` : ''}</Popup></CircleMarker>)}
      {layers.targets && targets.map(t => <CircleMarker key={t.id} center={[t.latitude, t.longitude]} radius={result ? covered.has(t.id) ? 5 : 4 : 4} pathOptions={{ color: result && covered.has(t.id) ? amber : blue, fillColor: result && covered.has(t.id) ? amber : blue, fillOpacity: result && covered.has(t.id) ? .8 : .16, weight: 1.5 }}><Popup><strong>{t.id}</strong><br />{t.data_kind === 'manual' ? 'Sector ingresado' : 'Celda derivada'}<br />{result ? covered.has(t.id) ? 'Cubierta geométricamente' : 'No cubierta' : 'Sin optimización'}</Popup></CircleMarker>)}
      {layers.radius && result && sites.filter(s => selected.has(s.id)).map(s => <Circle key={`r-${s.id}`} center={[s.latitude, s.longitude]} radius={radiusKm * 1000} pathOptions={{ color: sage, fillColor: sage, fillOpacity: .09, weight: 1 }} />)}
      {layers.candidates && sites.map(s => <CircleMarker key={s.id} center={[s.latitude, s.longitude]} radius={selected.has(s.id) ? 7 : 4} pathOptions={{ color: selected.has(s.id) ? sage : blue, fillColor: selected.has(s.id) ? sage : blue, fillOpacity: selected.has(s.id) ? 1 : .65, weight: selected.has(s.id) ? 2 : 1 }}><Popup><strong>{s.id}</strong><br />{s.data_kind === 'manual' ? 'Candidato ingresado' : 'Candidato experimental'}<br />{selected.has(s.id) ? 'Seleccionado por AG' : 'No seleccionado'}</Popup></CircleMarker>)}
    </MapContainer>
    <div className="map-layer-controls" aria-label="Capas del mapa">{toggles.map(t => <button key={t.key} className="layer-toggle" aria-pressed={layers[t.key]} onClick={() => setLayers(v => ({ ...v, [t.key]: !v[t.key] }))}>{t.label}</button>)}</div>
    <div className="map-legend"><div className="legend-item"><i className="legend-dot amber" />Registro observado</div><div className="legend-item"><i className="legend-dot outline" />Celda objetivo derivada</div><div className="legend-item"><i className="legend-dot" />Sitio candidato experimental</div><div className="legend-item"><i className="legend-dot sage" />Sitio seleccionado</div></div>
    {tileFailed && <div className="map-offline">El mapa base requiere conexión a internet</div>}
  </div>
}
