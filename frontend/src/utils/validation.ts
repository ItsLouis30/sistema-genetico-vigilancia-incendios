import type { GAConfig, ManualDraft, ManualRow, Point, ScenarioInput } from '../types/api'

export interface Validation<T> { value: T | null; errors: string[] }

function parseRows(rows: ManualRow[], label: string): Validation<Point[]> {
  const errors: string[] = []
  const ids = new Set<string>()
  const coordinates = new Set<string>()
  const points: Point[] = []
  if (!rows.length) errors.push(`Agrega al menos un ${label}.`)
  rows.forEach((row, index) => {
    const id = row.id.trim()
    const latitude = Number(row.latitude)
    const longitude = Number(row.longitude)
    const line = `${label} ${index + 1}`
    if (!id || /\s/.test(id)) errors.push(`${line}: el ID es obligatorio y no puede contener espacios.`)
    if (ids.has(id)) errors.push(`${line}: el ID ${id} está repetido.`)
    if (!row.latitude.trim() || !Number.isFinite(latitude) || latitude < -90 || latitude > 90)
      errors.push(`${line}: latitud fuera del rango −90 a 90°.`)
    if (!row.longitude.trim() || !Number.isFinite(longitude) || longitude < -180 || longitude > 180)
      errors.push(`${line}: longitud fuera del rango −180 a 180°.`)
    const coordinateKey = `${latitude},${longitude}`
    if (coordinates.has(coordinateKey)) errors.push(`${line}: coordenadas duplicadas.`)
    ids.add(id)
    coordinates.add(coordinateKey)
    if (id && Number.isFinite(latitude) && Number.isFinite(longitude))
      points.push({ id, latitude, longitude, data_kind: 'manual' })
  })
  return { value: errors.length ? null : points, errors }
}

export function validateScenario(mode: 'manual' | 'preloaded', manual: ManualDraft,
                                 kText: string, radiusText: string): Validation<ScenarioInput> {
  const errors: string[] = []
  const k = Number(kText)
  const radius_km = Number(radiusText)
  if (!kText.trim() || !Number.isInteger(k) || k < 1) errors.push('K debe ser un entero positivo.')
  if (!radiusText.trim() || !Number.isFinite(radius_km) || radius_km <= 0)
    errors.push('El radio debe ser mayor que cero kilómetros.')
  if (mode === 'preloaded') return {
    value: errors.length ? null : { mode, k, radius_km }, errors,
  }
  const targets = parseRows(manual.targets, 'sector objetivo')
  const sites = parseRows(manual.candidate_sites, 'sitio candidato')
  errors.push(...targets.errors, ...sites.errors)
  if (sites.value && Number.isInteger(k) && k > sites.value.length)
    errors.push(`K no puede superar los ${sites.value.length} sitios candidatos.`)
  return {
    value: errors.length || !targets.value || !sites.value ? null : {
      mode, scenario_id: 'escenario_manual', targets: targets.value,
      candidate_sites: sites.value, k, radius_km,
    }, errors,
  }
}

export function validateGa(draft: Record<keyof GAConfig, string>): Validation<GAConfig> {
  const fields = Object.fromEntries(Object.entries(draft).map(([key, value]) => [key, Number(value)])) as unknown as GAConfig
  const errors: string[] = []
  if (!Number.isInteger(fields.population_size) || fields.population_size < 4)
    errors.push('La población debe tener al menos 4 individuos.')
  if (!Number.isInteger(fields.generations) || fields.generations < 1)
    errors.push('Las generaciones deben ser un entero positivo.')
  if (!Number.isFinite(fields.mutation_probability) || fields.mutation_probability < 0 || fields.mutation_probability > 1)
    errors.push('La mutación debe estar entre 0 y 1.')
  if (!Number.isFinite(fields.crossover_probability) || fields.crossover_probability < 0 || fields.crossover_probability > 1)
    errors.push('El cruzamiento debe estar entre 0 y 1.')
  if (!Number.isInteger(fields.seed) || fields.seed < 0) errors.push('La semilla debe ser un entero no negativo.')
  if (!Number.isInteger(fields.tournament_size) || fields.tournament_size < 2 || fields.tournament_size > fields.population_size)
    errors.push('El torneo debe tener entre 2 y el tamaño de la población.')
  if (!Number.isInteger(fields.elite_count) || fields.elite_count < 1 || fields.elite_count >= fields.population_size)
    errors.push('El elitismo debe conservar entre 1 y población − 1 individuos.')
  for (const [key, value] of Object.entries(draft)) if (!value.trim()) errors.push(`El campo ${key} no puede estar vacío.`)
  return { value: errors.length ? null : fields, errors }
}
