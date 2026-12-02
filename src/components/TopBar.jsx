import { LogOut, Store, Tablet, LayoutDashboard } from 'lucide-react'
import Logo from './Logo'
import Badge from './Badge'

export const MODES = [
  { id: 'cashier', label: 'POS asistido', icon: Store },
  { id: 'kiosk', label: 'Autoatención', icon: Tablet },
  { id: 'admin', label: 'Administración', icon: LayoutDashboard },
]

export function ModeSwitch({ mode, onMode }) {
  return (
    <div className="inline-flex rounded-xl bg-slate-100 p-1" role="tablist" aria-label="Cambiar interfaz de demostración">
      {MODES.map(({ id, label, icon: Icon }) => (
        <button
          key={id}
          role="tab"
          aria-selected={mode === id}
          onClick={() => onMode(id)}
          className={`flex items-center gap-2 rounded-lg px-3.5 py-2 text-sm font-semibold transition-colors ${
            mode === id ? 'bg-navy-900 text-white shadow-sm' : 'text-slate-600 hover:bg-white'
          }`}
        >
          <Icon className="size-4" />
          <span className="max-sm:hidden">{label}</span>
        </button>
      ))}
    </div>
  )
}

export default function TopBar({ mode, onMode, onExit, extra }) {
  return (
    <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-2.5 sm:px-6">
      <Logo showSlogan />
      <div className="flex flex-wrap items-center gap-3">
        {extra}
        <Badge tone="info">Demostración</Badge>
        <ModeSwitch mode={mode} onMode={onMode} />
        <button onClick={onExit} className="flex items-center gap-1.5 rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100">
          <LogOut className="size-4" />
          <span className="max-sm:hidden">Salir</span>
        </button>
      </div>
    </header>
  )
}
