import Plot from 'react-plotly.js'
import type { GenerationRecord } from '../types/api'

export function ConvergencePlot({ history, compact = false }: { history: GenerationRecord[]; compact?: boolean }) {
  if (!history.length) return null
  const css = (key: string) => getComputedStyle(document.documentElement).getPropertyValue(key).trim()
  return <div className={`plot-wrap ${compact ? 'compact' : ''}`}>
    <Plot
      data={[
        { x: history.map((item) => item.generation), y: history.map((item) => item.best_fitness),
          type: 'scatter', mode: 'lines', name: 'Mejor fitness', line: { color: css('--color-sage'), width: 3 } },
        { x: history.map((item) => item.generation), y: history.map((item) => item.mean_fitness),
          type: 'scatter', mode: 'lines', name: 'Promedio', line: { color: css('--color-slateblue'), width: 1.5, dash: 'dot' } },
      ]}
      layout={{ autosize: true, height: compact ? 200 : 286, margin: { l: 42, r: 16, t: 12, b: 38 },
        paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
        font: { color: css('--color-muted'), family: 'Manrope, sans-serif', size: 11 },
        xaxis: { title: { text: 'Generación' }, gridcolor: css('--color-line'), zeroline: false },
        yaxis: { title: { text: 'Celdas' }, gridcolor: css('--color-line'), zeroline: false, rangemode: 'tozero' },
        legend: { orientation: 'h', x: 0, y: 1.2 }, hovermode: 'x unified' }}
      config={{ displayModeBar: false, responsive: true }}
      useResizeHandler style={{ width: '100%', height: compact ? 200 : 286 }} />
  </div>
}
