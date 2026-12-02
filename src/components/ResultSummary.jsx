import { CircleCheck, CircleDashed } from 'lucide-react'
import Badge from './Badge'
import { formatCLP } from '../lib/format'

// Bloque de resultado compartido entre POS asistido y autoatención.
export default function ResultSummary({ sale, compact = false }) {
  return (
    <div className="w-full space-y-4">
      <div className="text-center">
        <CircleCheck className={`mx-auto text-green-600 ${compact ? 'size-20' : 'size-24'}`} strokeWidth={1.4} />
        <h2 className={`mt-2 font-extrabold text-navy-900 ${compact ? 'text-3xl' : 'text-4xl'}`}>Pago simulado aprobado</h2>
        <p className="mt-1 text-slate-500">
          Operación ficticia <span className="font-bold text-slate-900">{sale.id}</span>
        </p>
      </div>

      <div className="rounded-2xl border border-slate-200 bg-white">
        <ul className="divide-y divide-slate-100">
          {sale.lines.map((l) => (
            <li key={l.name} className="flex justify-between gap-3 px-4 py-2.5 text-[15px]">
              <span className="min-w-0 truncate">{l.qty} × {l.name}</span>
              <span className="font-semibold tabular-nums">{formatCLP(l.total)}</span>
            </li>
          ))}
        </ul>
        <div className="flex items-end justify-between border-t border-slate-200 bg-slate-50 px-4 py-3 rounded-b-2xl">
          <span className="font-semibold">Total · {sale.method}</span>
          <span className="text-3xl font-extrabold tabular-nums text-navy-900">{formatCLP(sale.total)}</span>
        </div>
      </div>

      <div className="space-y-2">
        <StatusRow label="Documento tributario" value="No emitido — Integración futura con Blueline" />
        <StatusRow label="Estado ERP" value="No sincronizado — Integración futura" />
      </div>
      <p className="text-center text-xs text-slate-400">Este resultado no es un comprobante ni un documento tributario.</p>
    </div>
  )
}

function StatusRow({ label, value }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3">
      <span className="flex items-center gap-2 text-sm font-semibold text-slate-700">
        <CircleDashed className="size-4 text-slate-400" /> {label}
      </span>
      <Badge tone="neutral" className="whitespace-normal text-right">{value}</Badge>
    </div>
  )
}
