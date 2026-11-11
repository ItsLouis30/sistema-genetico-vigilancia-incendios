import type { OptimizeResponse } from '../types/api'

function saveBlob(content: string, filename: string, type: string): void {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  anchor.click()
  URL.revokeObjectURL(url)
}

export const downloadJson = (value: unknown, filename: string): void =>
  saveBlob(JSON.stringify(value, null, 2), filename, 'application/json;charset=utf-8')

export function downloadResultCsv(response: OptimizeResponse): void {
  const selected = new Set(response.genetic.coverage.selected_site_ids)
  const rows = response.scenario.candidate_sites.filter((site) => selected.has(site.id))
  const lines = ['sitio_id,latitud,longitud,radio_km,fitness_celdas,semilla',
    ...rows.map((site) => [site.id, site.latitude, site.longitude,
      response.scenario.parameters.radius_km, response.genetic.coverage.fitness,
      response.genetic.seed].join(','))]
  saveBlob(lines.join('\n'), 'sitios-seleccionados.csv', 'text/csv;charset=utf-8')
}
