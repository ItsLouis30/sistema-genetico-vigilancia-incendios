import {
  ChartNoAxesCombined, CircleHelp, Clock3, Dna, GitCompareArrows,
  MapPinned, Network, SlidersHorizontal, Trees,
} from 'lucide-react'
import type { ReactNode } from 'react'

export type View = 'overview' | 'scenario' | 'optimization' | 'comparison' | 'graph' | 'experiments' | 'history'

const navigation: { id: View; label: string; icon: typeof Trees }[] = [
  { id: 'overview', label: 'Panel general', icon: MapPinned },
  { id: 'scenario', label: 'Escenario', icon: SlidersHorizontal },
  { id: 'optimization', label: 'Optimización', icon: Dna },
  { id: 'comparison', label: 'Comparación', icon: GitCompareArrows },
  { id: 'graph', label: 'Grafo bipartito', icon: Network },
  { id: 'experiments', label: 'Cuatro corridas', icon: ChartNoAxesCombined },
  { id: 'history', label: 'Historial', icon: Clock3 },
]

interface Props {
  active: View
  onNavigate: (view: View) => void
  onHelp: () => void
  connection: 'online' | 'offline' | 'checking'
  scenarioName: string
  origin: string
  children: ReactNode
}

export function Layout({ active, onNavigate, onHelp, connection, scenarioName, origin, children }: Props) {
  return <div className="app-shell">
    <aside className="sidebar" aria-label="Navegación principal">
      <div className="brand" title="Vigía Forestal"><div className="brand-mark"><Trees size={22} strokeWidth={1.8} /></div></div>
      <nav className="side-nav">
        {navigation.map(({ id, label, icon: Icon }) =>
          <button key={id} type="button" className={`nav-item ${active === id ? 'active' : ''}`}
            aria-current={active === id ? 'page' : undefined} aria-label={label} title={label}
            onClick={() => onNavigate(id)}><Icon size={19} strokeWidth={1.8} /><span>{label}</span></button>)}
      </nav>
      <div className="sidebar-foot" title="UNMSM · Sistemas Inteligentes"><span>UNMSM</span></div>
    </aside>
    <div className="main-shell">
      <header className="topbar">
        <div className="topbar-title"><span className="topbar-app">Vigía Forestal</span>
          <span className="topbar-separator" aria-hidden="true" />
          <span className="topbar-scenario" title={scenarioName}>{scenarioName}</span>
        </div>
        <div className="topbar-actions">
          <span className="source-tag" title="Origen del escenario">{origin}</span>
          <span className={`connection ${connection}`} role="status" aria-live="polite">
            <span className="connection-dot" />{connection === 'online' ? 'Backend conectado' : connection === 'checking' ? 'Comprobando…' : 'Sin conexión'}
          </span>
          <button type="button" className="icon-button" title="Ayuda metodológica" aria-label="Abrir ayuda metodológica" onClick={onHelp}><CircleHelp size={19} /></button>
        </div>
      </header>
      <main id="main-content" className={`main-content ${active === 'overview' ? 'workspace-view' : ''}`}>{children}</main>
    </div>
  </div>
}

export function SectionHeading({ title, description, action }: { title: string; description?: string; action?: ReactNode }) {
  return <div className="section-heading"><div><h1>{title}</h1>{description && <p>{description}</p>}</div>{action}</div>
}

export function EmptyState({ title, description, icon }: { title: string; description: string; icon?: ReactNode }) {
  return <div className="empty-state">{icon && <div className="empty-icon">{icon}</div>}<strong>{title}</strong><p>{description}</p></div>
}

export function Notice({ tone = 'info', children }: { tone?: 'info' | 'error' | 'warning'; children: ReactNode }) {
  return <div className={`notice ${tone}`} role={tone === 'error' ? 'alert' : 'status'}>{children}</div>
}
