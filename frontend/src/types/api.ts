export type Mode = 'preloaded' | 'manual'

export interface Point {
  id: string
  latitude: number
  longitude: number
  data_kind?: 'manual' | 'derived_from_observed_records' | 'experimental_candidate'
}

export interface Scenario {
  schema_version: string
  mode: Mode
  scenario_id: string | null
  region: string | null
  targets: Point[]
  candidate_sites: Point[]
  parameters: { k: number; radius_km: number; cell_size_km: number | null }
  source_snapshot_id: string | null
  observed_record_count: number | null
}

export type ScenarioInput =
  | { mode: 'preloaded'; k?: number; radius_km?: number }
  | { mode: 'manual'; scenario_id?: string; targets: Point[]; candidate_sites: Point[]; k: number; radius_km: number }

export interface ScenarioTrace {
  scenario_id: string | null
  scenario_sha256: string
  source_snapshot_id: string | null
  source_snapshot_manifest_sha256: string | null
  processed_scenario_sha256: string | null
  data_origin: 'user_input' | 'minam_2024_derived'
  radius_kind: 'experimental'
  fitness_unit: 'distinct_historical_target_cells'
}

export interface DatasetInfo {
  id: string
  region: string
  publisher: string
  retrieved_at_utc: string
  catalog_url: string
  license_note: string
  observed_record_count: number
  target_count: number
  candidate_count: number
  default_parameters: { k: number; radius_km: number; cell_size_km: number | null }
  trace: ScenarioTrace
  candidate_kind: string
}

export interface CoverageSummary {
  target_count: number
  candidate_count: number
  k: number
  radius_km: number
  individually_coverable_target_count: number
  unreachable_target_ids: string[]
  targets_within_radius_by_site: Record<string, number>
}

export interface PreviewResponse {
  scenario: Scenario
  trace: ScenarioTrace
  coverage_summary: CoverageSummary
  interpretation: string
}

export interface HistoricalRecord {
  object_id: number
  latitude: number
  longitude: number
  recorded_date: string | null
}

export interface HistoricalRecordsResponse {
  source_snapshot_id: string
  source: 'MINAM'
  year: 2024
  coordinate_system: 'WGS84'
  records: HistoricalRecord[]
  note: string
}

export interface GAConfig {
  population_size: number
  generations: number
  mutation_probability: number
  crossover_probability: number
  seed: number
  tournament_size: number
  elite_count: number
}

export interface CoverageResult {
  selected_site_ids: string[]
  covered_target_ids: string[]
  uncovered_target_ids: string[]
  covered_count: number
  total_targets: number
  coverage_percentage: number
  fitness: number
}

export interface GenerationRecord {
  generation: number
  best_fitness: number
  mean_fitness: number
  evaluations: number
}

export interface OptimizationResult {
  method: string
  coverage: CoverageResult
  chromosome: number[]
  evaluations: number
  elapsed_seconds: number
  seed: number | null
  config: GAConfig | null
  history: GenerationRecord[]
  repair_method: string | null
}

export interface OptimizeResponse {
  scenario: Scenario
  trace: ScenarioTrace
  genetic: OptimizationResult
  random: OptimizationResult
  greedy: OptimizationResult
  exact: OptimizationResult | null
  interpretation: string
}

export interface ExperimentRun {
  run_number: number
  changed_parameter: string
  result: OptimizationResult
}

export interface FourRunsResponse {
  scenario: Scenario
  trace: ScenarioTrace
  runs: ExperimentRun[]
  random: OptimizationResult
  greedy: OptimizationResult
  exact: OptimizationResult | null
  interpretation: string
}

export interface GraphPreviewResponse {
  available: boolean
  node_count: number
  edge_count: number
  nodes: { key: string; id: string; kind: 'site' | 'target' }[]
  edges: { site_id: string; target_id: string }[]
  reason: string | null
  note: string
}

export interface ManualRow { id: string; latitude: string; longitude: string }
export interface ManualDraft { targets: ManualRow[]; candidate_sites: ManualRow[] }
