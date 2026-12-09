import { useEffect, useState } from 'react'
import { MapPin, Monitor } from 'lucide-react'
import Logo from '../../components/Logo'
import Button from '../../components/Button'
import { api, pref } from '../api'
import { Alerta, Spinner, Vacio } from '../ui'

export default function Seleccion({ onOk, onSalir }) {
  const [ops, setOps] = useState(null)
  const [sucursal, setSucursal] = useState(null)
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)

  const elegir = async (id_terminal) => {
    setEnviando(true)
    setError(null)
    try {
      const r = await api('caja', '/caja/seleccionar', { method: 'POST', body: { id_terminal } })
      pref.set('ultima_caja', id_terminal)
      onOk(r.token)
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  useEffect(() => {
    api('caja', '/caja/opciones').then((d) => {
      setOps(d)
      if (d.turno_abierto) return elegir(d.turno_abierto.id_terminal) // retoma su caja abierta
      const ultima = pref.get('ultima_caja')
      const conUltima = d.sucursales.find((s) => s.cajas.some((c) => c.id_terminal === ultima))
      setSucursal((conUltima || (d.sucursales.length === 1 ? d.sucursales[0] : null))?.id_sucursal ?? null)
    }).catch((e) => setError(e.message))
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const actual = ops?.sucursales.find((s) => s.id_sucursal === sucursal)
  const ultima = pref.get('ultima_caja')

  return (
    <div className="min-h-full bg-slate-100">
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-5 py-3">
        <Logo />
        <Button variant="ghost" onClick={onSalir}>Salir</Button>
      </header>
      <main className="mx-auto max-w-4xl space-y-6 p-5">
        <Alerta tono="error">{error}</Alerta>
        {!ops ? <div className="grid place-items-center py-20"><Spinner /></div> : (
          <>
            <section>
              <h1 className="mb-3 text-2xl font-bold text-navy-900">1. ¿En qué sucursal o evento trabajará?</h1>
              {ops.sucursales.length === 0 && <Vacio>No hay sucursales activas. Un administrador debe crear una.</Vacio>}
              <div className="grid gap-3 sm:grid-cols-2">
                {ops.sucursales.map((s) => (
                  <button key={s.id_sucursal} onClick={() => setSucursal(s.id_sucursal)}
                          className={`flex items-center gap-3 rounded-2xl border-2 bg-white p-4 text-left transition ${sucursal === s.id_sucursal ? 'border-navy-900 shadow-md' : 'border-slate-200 hover:border-navy-300'}`}>
                    <span className="grid size-12 place-items-center rounded-xl bg-navy-50 text-navy-700"><MapPin className="size-6" /></span>
                    <span><span className="block text-lg font-bold">{s.nombre}</span><span className="text-sm capitalize text-slate-500">{s.tipo} · {s.cajas.length} caja(s)</span></span>
                  </button>
                ))}
              </div>
            </section>
            {actual && (
              <section>
                <h2 className="mb-3 text-2xl font-bold text-navy-900">2. Elija la caja</h2>
                {actual.cajas.length === 0 && <Vacio>Esta sucursal no tiene cajas configuradas.</Vacio>}
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                  {actual.cajas.map((c) => (
                    <button key={c.id_terminal} disabled={!!c.en_uso_por || enviando} onClick={() => elegir(c.id_terminal)}
                            className={`rounded-2xl border-2 bg-white p-5 text-left transition disabled:cursor-not-allowed disabled:opacity-60 ${c.id_terminal === ultima ? 'border-navy-600' : 'border-slate-200 hover:border-navy-300'}`}>
                      <Monitor className="mb-2 size-7 text-navy-700" />
                      <span className="block text-xl font-bold">{c.nombre}</span>
                      <span className="text-sm text-slate-500">
                        {c.en_uso_por ? `En uso por ${c.en_uso_por}` : c.id_terminal === ultima ? 'Última usada en este equipo' : 'Disponible'}
                      </span>
                    </button>
                  ))}
                </div>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  )
}
