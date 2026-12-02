import { Store, LayoutDashboard, Tablet, ArrowRight } from 'lucide-react'
import Logo from '../components/Logo'
import Badge from '../components/Badge'
import Disclaimer from '../components/Disclaimer'

const OPTIONS = [
  { mode: 'cashier', icon: Store, title: 'Cajero', subtitle: 'POS asistido', text: 'Venta rápida con catálogo visual, carro y cobro simulado.' },
  { mode: 'admin', icon: LayoutDashboard, title: 'Administrador', subtitle: 'Panel conceptual', text: 'Indicadores, operaciones y estado de integraciones futuras.' },
  { mode: 'kiosk', icon: Tablet, title: 'Autoatención', subtitle: 'Tótem táctil', text: 'Flujo guiado para que el cliente compre sin ayuda.' },
]

export default function LoginScreen({ onSelect }) {
  return (
    <div className="flex min-h-full flex-col bg-slate-100">
      <div className="flex justify-end p-4 sm:p-6">
        <Badge tone="info">Prototipo académico — Demostración</Badge>
      </div>

      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col items-center justify-center px-5 pb-10">
        <Logo size="lg" showSlogan />
        <h1 className="mt-10 text-2xl font-bold text-slate-900 sm:text-3xl">Selecciona una interfaz de demostración</h1>
        <p className="mt-2 text-center text-slate-500">
          No hay autenticación real: la selección solo determina qué pantalla se muestra.
        </p>

        <div className="mt-8 grid w-full gap-4 md:grid-cols-3">
          {OPTIONS.map(({ mode, icon: Icon, title, subtitle, text }) => (
            <button
              key={mode}
              onClick={() => onSelect(mode)}
              className="group flex min-h-56 flex-col items-start rounded-2xl border-2 border-slate-200 bg-white p-6 text-left transition-all hover:border-navy-600 hover:shadow-lg active:scale-[0.99]"
            >
              <span className="grid size-14 place-items-center rounded-xl bg-navy-900 text-white">
                <Icon className="size-7" />
              </span>
              <span className="mt-5 text-2xl font-bold text-navy-900">{title}</span>
              <span className="text-sm font-semibold text-slate-500">{subtitle}</span>
              <span className="mt-3 flex-1 text-slate-600">{text}</span>
              <span className="mt-4 flex items-center gap-1 font-semibold text-navy-700">
                Entrar <ArrowRight className="size-4 transition-transform group-hover:translate-x-1" />
              </span>
            </button>
          ))}
        </div>
      </main>

      <footer className="py-4">
        <Disclaimer text="Prototipo académico — Sin operaciones reales" />
      </footer>
    </div>
  )
}
