import { Dna, Play } from 'lucide-react'
import { ConvergencePlot } from '../components/ConvergencePlot'
import { EmptyState, Notice, SectionHeading } from '../components/Layout'
import type { GAConfig, OptimizeResponse } from '../types/api'
import { validateGa } from '../utils/validation'
import { useState } from 'react'

const descriptions: { key: keyof GAConfig; label: string; help: string; step?: string }[] = [
  { key: 'population_size', label: 'Tamaño de población', help: 'Soluciones por generación.' },
  { key: 'generations', label: 'Generaciones', help: 'Iteraciones máximas del algoritmo.' },
  { key: 'mutation_probability', label: 'Probabilidad de mutación', help: 'Probabilidad bit-flip por gen (0–1).', step: '0.01' },
  { key: 'crossover_probability', label: 'Probabilidad de cruzamiento', help: 'Probabilidad de cruzamiento de un punto (0–1).', step: '0.01' },
  { key: 'seed', label: 'Semilla aleatoria', help: 'Permite repetir exactamente esta configuración.' },
  { key: 'tournament_size', label: 'Participantes por torneo', help: 'Individuos que compiten en cada selección.' },
  { key: 'elite_count', label: 'Élite conservada', help: 'Mejores individuos preservados entre generaciones.' },
]
const steps = [
  ['Cromosoma binario', 'Cada gen indica si un sitio candidato fue seleccionado. La suma es exactamente K.'],
  ['Población inicial', 'Soluciones factibles diversas generadas con la semilla indicada.'],
  ['Selección por torneo', 'Compiten individuos y se eligen progenitores según su fitness.'],
  ['Cruzamiento de un punto', 'Se intercambian segmentos entre progenitores.'],
  ['Mutación bit-flip', 'Cada gen puede cambiar de 0 a 1 o viceversa.'],
  ['Reparación', 'Se restablece la cardinalidad K cuando un operador la altera.'],
  ['Elitismo y fitness', 'Se conservan las mejores soluciones y se cuentan celdas distintas cubiertas.'],
]

export function Optimization({ draft, setDraft, result, onRun, running, ready, k, radiusKm, onScenario }: { draft: Record<keyof GAConfig, string>; setDraft: (draft: Record<keyof GAConfig, string>) => void; result: OptimizeResponse | null; onRun: (ga: GAConfig) => void; running: boolean; ready: boolean; k: number | null; radiusKm: number | null; onScenario: () => void }) {
  const [errors, setErrors] = useState<string[]>([])
  const run = () => { const valid = validateGa(draft); setErrors(valid.errors); if (valid.value) onRun(valid.value) }
  return <><SectionHeading title="Optimización genética" description="Configura el algoritmo y observa la convergencia real de la corrida. El fitness cuenta celdas objetivo distintas cubiertas geométricamente." action={<button className="button primary" onClick={run} disabled={!ready || running}><Play size={15} />{running ? 'Ejecutando…' : 'Ejecutar AG'}</button>} />
    <div className="config-layout"><div className="panel-stack"><Notice>Escenario activo: K = {k ?? '—'} sitios; radio experimental = {radiusKm ?? '—'} km. <button className="button small ghost" onClick={onScenario}>Editar escenario</button></Notice><section className="panel"><div className="panel-heading"><h2>Parámetros del algoritmo</h2></div><div className="panel-body form-grid">{descriptions.map(d => <div className="field" key={d.key}><label htmlFor={`ga-${d.key}`}>{d.label}</label><input id={`ga-${d.key}`} type="number" step={d.step ?? '1'} min="0" value={draft[d.key]} onChange={e => setDraft({ ...draft, [d.key]: e.target.value })} /><small>{d.help}</small></div>)}</div></section>
      {errors.length > 0 && <Notice tone="error"><ul className="error-list">{errors.map((e, i) => <li key={i}>{e}</li>)}</ul></Notice>}
      <section className="panel"><div className="panel-heading"><h2>Convergencia por generación</h2></div>{result ? <ConvergencePlot history={result.genetic.history} /> : <EmptyState icon={<Dna size={22} />} title="Sin datos de ejecución" description="La curva se muestra al completar una corrida válida en el backend." />}</section>
      {result && <section className="panel"><div className="panel-heading"><h2>Mejor solución encontrada</h2></div><div className="panel-body"><div className="small-list"><div className="small-list-row"><span>Fitness</span><strong>{result.genetic.coverage.fitness} celdas</strong></div><div className="small-list-row"><span>Cobertura</span><strong>{result.genetic.coverage.coverage_percentage.toFixed(1)} %</strong></div><div className="small-list-row"><span>Evaluaciones</span><strong>{result.genetic.evaluations.toLocaleString('es-PE')}</strong></div><div className="small-list-row"><span>Sitios</span><strong>{result.genetic.coverage.selected_site_ids.join(', ')}</strong></div></div><p className="subtle micro">Cromosoma</p><code className="code-chip">{result.genetic.chromosome.join('')}</code></div></section>}
    </div><aside className="panel"><div className="panel-heading"><h2>Cómo funciona</h2></div><div className="panel-body method-list">{steps.map(([name, detail], i) => <div className="method-step" key={name}><span>{String(i + 1).padStart(2, '0')}</span><div><strong>{name}</strong><p>{detail}</p></div></div>)}</div></aside></div>
  </>
}
