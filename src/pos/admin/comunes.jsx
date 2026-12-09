import { Select } from '../ui'

export function SelectorSucursal({ sucursal, setSucursal, sucursales }) {
  return (
    <Select className="max-w-xs" value={sucursal ?? ''} onChange={(e) => setSucursal(Number(e.target.value))} aria-label="Sucursal">
      {sucursales.map((s) => <option key={s.id_sucursal} value={s.id_sucursal}>{s.nombre}{s.estado === 'cerrada' ? ' (cerrada)' : ''}</option>)}
    </Select>
  )
}

export function Titulo({ children, accion }) {
  return (
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-2xl font-bold text-navy-900">{children}</h1>
      {accion && <div className="flex flex-wrap items-center gap-2">{accion}</div>}
    </div>
  )
}

export function Tarjeta({ titulo, accion, children, className = '' }) {
  return (
    <section className={`rounded-2xl border border-slate-200 bg-white ${className}`}>
      {(titulo || accion) && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3">
          <h2 className="font-bold text-slate-900">{titulo}</h2>{accion}
        </div>
      )}
      <div className="p-5">{children}</div>
    </section>
  )
}

export function Tabla({ columnas, filas, vacio = 'Sin datos.' }) {
  if (!filas.length) return <p className="py-6 text-center text-sm text-slate-500">{vacio}</p>
  return (
    <div className="scroll-thin overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
          <tr>{columnas.map((c, i) => <th key={i} className={`whitespace-nowrap px-3 py-2.5 font-semibold ${c.derecha ? 'text-right' : ''}`}>{c.t}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {filas.map((f, i) => (
            <tr key={f.key ?? i} className="hover:bg-slate-50">
              {f.celdas.map((c, j) => <td key={j} className={`px-3 py-2.5 ${columnas[j]?.derecha ? 'text-right tabular-nums' : ''}`}>{c}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function Kpi({ label, valor, nota }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4">
      <div className="text-sm font-semibold text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-extrabold tabular-nums text-navy-900">{valor}</div>
      {nota && <div className="text-xs text-slate-500">{nota}</div>}
    </div>
  )
}
