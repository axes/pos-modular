import { Receipt, Wallet, Boxes, Landmark, CreditCard, FileText, Database, Circle } from 'lucide-react'
import TopBar from '../../components/TopBar'
import Disclaimer from '../../components/Disclaimer'
import Badge from '../../components/Badge'
import { PRODUCTS } from '../../data/products'
import { formatCLP } from '../../lib/format'

const INTEGRATIONS = [
  { name: 'Transbank', detail: 'Pagos electrónicos', icon: CreditCard },
  { name: 'Blueline', detail: 'Documentos tributarios electrónicos', icon: FileText },
  { name: 'ERP', detail: 'Sincronización administrativa', icon: Database },
]

function Kpi({ icon: Icon, label, value, hint }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-center gap-3 text-slate-500">
        <span className="grid size-10 place-items-center rounded-xl bg-navy-50 text-navy-700"><Icon className="size-5" /></span>
        <span className="text-sm font-semibold">{label}</span>
      </div>
      <div className="mt-3 text-3xl font-extrabold tabular-nums text-navy-900">{value}</div>
      <div className="mt-1 text-xs text-slate-500">{hint}</div>
    </div>
  )
}

export default function AdminScreen({ nav, sales }) {
  const approved = sales.filter((s) => s.status === 'Aprobado')
  const total = approved.reduce((s, x) => s + x.total, 0)

  return (
    <div className="flex h-full flex-col bg-slate-50">
      <TopBar {...nav} />
      <main className="scroll-thin flex-1 overflow-y-auto p-4 sm:p-6">
        <div className="mx-auto max-w-6xl space-y-6">
          <div className="flex flex-wrap items-end justify-between gap-2">
            <div>
              <h1 className="text-3xl font-bold text-navy-900">Panel administrativo</h1>
              <p className="text-slate-500">Vista conceptual de cómo podría evolucionar el producto. Datos ficticios.</p>
            </div>
            <Badge tone="neutral">Resumen de la jornada (simulado)</Badge>
          </div>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Kpi icon={Receipt} label="Ventas simuladas" value={approved.length} hint="Operaciones aprobadas en la demo" />
            <Kpi icon={Wallet} label="Total de ventas simuladas" value={formatCLP(total)} hint="Suma de operaciones aprobadas" />
            <Kpi icon={Boxes} label="Productos registrados" value={PRODUCTS.length} hint="Catálogo ficticio de demostración" />
            <Kpi icon={Landmark} label="Estado de caja" value="Abierta" hint="Caja 1 · apertura 09:00 (ficticia)" />
          </div>

          <div className="grid gap-6 xl:grid-cols-[1fr_22rem]">
            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
              <div className="border-b border-slate-200 px-5 py-4">
                <h2 className="text-lg font-bold text-slate-900">Operaciones ficticias</h2>
              </div>
              <div className="scroll-thin overflow-x-auto">
                <table className="w-full min-w-[34rem] text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      {['N° operación', 'Hora', 'Origen', 'Medio', 'Ítems', 'Total', 'Estado'].map((h) => (
                        <th key={h} className={`px-4 py-3 font-semibold ${h === 'Total' || h === 'Ítems' ? 'text-right' : ''}`}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {sales.map((s) => (
                      <tr key={s.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3 font-semibold text-navy-900">{s.id}</td>
                        <td className="px-4 py-3 text-slate-600">{s.time}</td>
                        <td className="px-4 py-3">{s.source}</td>
                        <td className="px-4 py-3">{s.method}</td>
                        <td className="px-4 py-3 text-right tabular-nums">{s.items}</td>
                        <td className="px-4 py-3 text-right font-semibold tabular-nums">{formatCLP(s.total)}</td>
                        <td className="px-4 py-3">
                          <Badge tone={s.status === 'Aprobado' ? 'success' : 'danger'}>{s.status} (simulado)</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>

            <section className="h-fit rounded-2xl border border-slate-200 bg-white">
              <div className="border-b border-slate-200 px-5 py-4">
                <h2 className="text-lg font-bold text-slate-900">Integraciones</h2>
                <p className="text-sm text-slate-500">Previstas para etapas posteriores.</p>
              </div>
              <ul className="divide-y divide-slate-100">
                {INTEGRATIONS.map(({ name, detail, icon: Icon }) => (
                  <li key={name} className="flex items-start gap-3 px-5 py-4">
                    <span className="grid size-10 shrink-0 place-items-center rounded-xl bg-slate-100 text-slate-500"><Icon className="size-5" /></span>
                    <div className="min-w-0 flex-1 space-y-1.5">
                      <div>
                        <div className="font-semibold text-slate-900">{name}</div>
                        <div className="text-xs text-slate-500">{detail}</div>
                      </div>
                      <Badge tone="neutral"><Circle className="size-2 fill-slate-400 text-slate-400" /> No conectado / Futuro</Badge>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          </div>
        </div>
      </main>
      <footer className="border-t border-slate-200 bg-white py-1.5"><Disclaimer /></footer>
    </div>
  )
}
