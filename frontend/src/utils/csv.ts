import Papa from 'papaparse'
import type { ManualRow } from '../types/api'

export function parsePointCsv(text: string): ManualRow[] {
  const result = Papa.parse<Record<string, string>>(text.replace(/^\uFEFF/, ''), {
    header: true, skipEmptyLines: 'greedy', transformHeader: (header) => header.trim().toLowerCase(),
  })
  if (result.errors.length) throw new Error(`CSV inválido: ${result.errors[0].message}`)
  const headers = result.meta.fields ?? []
  const lat = headers.includes('latitude') ? 'latitude' : 'latitud'
  const lon = headers.includes('longitude') ? 'longitude' : 'longitud'
  if (!headers.includes('id') || !headers.includes(lat) || !headers.includes(lon))
    throw new Error('El CSV necesita columnas id, latitude, longitude (o latitud, longitud).')
  if (!result.data.length) throw new Error('El CSV no contiene registros.')
  return result.data.map((row) => ({
    id: (row.id ?? '').trim(), latitude: (row[lat] ?? '').trim(), longitude: (row[lon] ?? '').trim(),
  }))
}
